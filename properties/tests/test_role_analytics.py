from datetime import timedelta

from django.test import Client as HttpClient
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from properties.models import Deal, Favorite, Inquiry, Property, VisitRequest
from properties.services import (
    AccountAnalytics,
    AgencyAnalytics,
    AgentAnalytics,
    Period,
)
from properties.tests.factories import (
    make_agency,
    make_agent,
    make_client,
    make_customer,
    make_property,
    make_superadmin,
)


def period(key='30d', **params):
    params['period'] = key
    return Period.resolve(RequestFactory().get('/', params))


def backdate(model, pk, field, days_ago):
    model.objects.filter(pk=pk).update(**{field: timezone.now() - timedelta(days=days_ago)})


class RoleFixture(TestCase):

    def setUp(self):
        self.period = period()

        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.other_agent = make_agent(self.agency, 'Besi Alpha')

        self.rival = make_agency('Beta')
        self.rival_agent = make_agent(self.rival, 'Beni Beta')

        self.customer = make_customer('blerta')

        self.mine = make_property(self.agency, self.agent, title='Prona ime', city='Tiranë')
        self.theirs = make_property(self.agency, self.other_agent, title='Prona e kolegut',
                                    city='Durrës', status='sold', available=False)
        self.foreign = make_property(self.rival, self.rival_agent, title='Prona e rivalit',
                                     city='Vlorë')


class AgencyAnalyticsTests(RoleFixture):

    def setUp(self):
        super().setUp()
        self.analytics = AgencyAnalytics(self.agency)

    def kpi(self, key):
        return next(item for item in self.analytics.kpis(self.period) if item['key'] == key)

    def test_kpi_keys(self):
        keys = [item['key'] for item in self.analytics.kpis(self.period)]
        self.assertEqual(keys, ['properties', 'agents', 'leads', 'deals', 'volume'])

    def test_properties_are_scoped_to_the_agency(self):
        self.assertEqual(self.kpi('properties')['total'], 2)
        self.assertNotIn(self.foreign, self.analytics.properties())

    def test_agents_are_scoped_to_the_agency(self):
        self.assertEqual(self.kpi('agents')['total'], 2)
        self.assertNotIn(self.rival_agent, self.analytics.agents())

    def test_volume_sums_only_own_deals(self):
        make_deal = lambda agency, price: Deal.objects.create(
            agency=agency, client=make_client(agency), price=price, paid=0)
        make_deal(self.agency, 120000)
        make_deal(self.rival, 900000)

        self.assertEqual(self.kpi('volume')['total'], 120000)
        self.assertTrue(self.kpi('volume')['money'])

    def test_new_counts_exclude_older_records(self):
        backdate(Property, self.theirs.pk, 'created_at', 200)
        kpi = self.kpi('properties')
        self.assertEqual(kpi['total'], 2)
        self.assertEqual(kpi['new'], 1)

    def test_sparkline_length_matches_buckets(self):
        expected = len(self.period.buckets())
        for kpi in self.analytics.kpis(self.period):
            with self.subTest(kpi=kpi['key']):
                self.assertEqual(len(kpi['spark']), expected)

    def test_payload_sections(self):
        payload = self.analytics.payload(self.period)
        for key in ['property_activity', 'revenue', 'property_status', 'property_types',
                    'agent_performance', 'leads_over_time', 'lead_funnel',
                    'top_locations', 'top_viewed']:
            self.assertIn(key, payload)

    def test_payload_excludes_platform_only_sections(self):
        payload = self.analytics.payload(self.period)
        self.assertNotIn('agency_performance', payload)
        self.assertNotIn('user_growth', payload)

    def test_series_align_with_labels(self):
        payload = self.analytics.payload(self.period)
        for key in ['property_activity', 'revenue', 'leads_over_time']:
            block = payload[key]
            for series in block['series']:
                with self.subTest(chart=key, series=series['label']):
                    self.assertEqual(len(series['data']), len(block['labels']))

    def test_top_locations_only_lists_own_cities(self):
        cities = self.analytics.payload(self.period)['top_locations']['labels']
        self.assertNotIn('Vlorë', cities)
        self.assertCountEqual(cities, ['Tiranë', 'Durrës'])

    def test_agent_performance_rejects_unknown_metric(self):
        result = self.analytics.payload(self.period, agent_metric='__proto__')['agent_performance']
        self.assertEqual(result['metric'], 'properties')

    def test_revenue_metric_switching(self):
        client = make_client(self.agency)
        Deal.objects.create(agency=self.agency, client=client, price=1000, paid=0,
                            type=Deal.TYPE_SALE)
        Deal.objects.create(agency=self.agency, client=client, price=500, paid=0,
                            type=Deal.TYPE_RENT)

        def total(metric):
            block = self.analytics.payload(self.period, revenue_metric=metric)['revenue']
            return sum(block['series'][0]['data'])

        self.assertEqual(total('volume'), 1500)
        self.assertEqual(total('transactions'), 2)
        self.assertEqual(total('sales'), 1)
        self.assertEqual(total('rentals'), 1)

    def test_pending_hides_zero_rows_and_surfaces_real_ones(self):
        empty = AgencyAnalytics(make_agency('Gamma'))
        self.assertEqual(empty.pending_actions(), [])

        Inquiry.objects.create(property=self.mine, agency=self.agency, agent=self.agent,
                               name='Klient', email='k@t.al', message='Interesim')
        labels = [str(item['label']) for item in self.analytics.pending_actions()]
        self.assertIn('kërkesa të reja', labels)
        self.assertIn('prona jo aktive', labels)

    def test_pending_counts_ignore_other_agencies(self):
        Inquiry.objects.create(property=self.foreign, agency=self.rival, agent=self.rival_agent,
                               name='Klient', email='k@t.al', message='Interesim')
        labels = [str(item['label']) for item in self.analytics.pending_actions()]
        self.assertNotIn('kërkesa të reja', labels)

    def test_activity_is_scoped_and_sorted_newest_first(self):
        events = self.analytics.recent_activity(10)
        self.assertTrue(events)
        self.assertEqual([e['at'] for e in events], sorted((e['at'] for e in events), reverse=True))
        self.assertFalse(any('rivalit' in str(event['text']) for event in events))

    def test_activity_respects_limit(self):
        for index in range(12):
            make_property(self.agency, self.agent, title=f'P{index}')
        self.assertEqual(len(self.analytics.recent_activity(5)), 5)

    def test_empty_agency_payload_is_safe(self):
        payload = AgencyAnalytics(make_agency('Gamma')).payload(self.period)
        self.assertEqual(payload['property_status']['data'], [])
        self.assertEqual(payload['top_locations']['labels'], [])
        self.assertTrue(all(value == 0 for value in payload['revenue']['series'][0]['data']))


class AgentAnalyticsTests(RoleFixture):

    def setUp(self):
        super().setUp()
        self.analytics = AgentAnalytics(self.agent)

    def kpi(self, key):
        return next(item for item in self.analytics.kpis(self.period) if item['key'] == key)

    def test_kpi_keys(self):
        keys = [item['key'] for item in self.analytics.kpis(self.period)]
        self.assertEqual(keys, ['properties', 'leads', 'visits', 'deals', 'views'])

    def test_properties_exclude_colleagues_and_rivals(self):
        self.assertEqual(self.kpi('properties')['total'], 1)
        listed = list(self.analytics.properties())
        self.assertIn(self.mine, listed)
        self.assertNotIn(self.theirs, listed)
        self.assertNotIn(self.foreign, listed)

    def test_agent_properties_are_a_subset_of_the_agency(self):
        agency_ids = set(AgencyAnalytics(self.agency).properties().values_list('pk', flat=True))
        agent_ids = set(self.analytics.properties().values_list('pk', flat=True))
        self.assertTrue(agent_ids.issubset(agency_ids))

    def test_views_kpi_sums_own_listings(self):
        Property.objects.filter(pk=self.mine.pk).update(views_count=40)
        Property.objects.filter(pk=self.theirs.pk).update(views_count=500)
        self.assertEqual(self.kpi('views')['total'], 40)

    def test_leads_are_scoped_to_the_agent(self):
        Inquiry.objects.create(property=self.mine, agency=self.agency, agent=self.agent,
                               name='A', email='a@t.al', message='m')
        Inquiry.objects.create(property=self.theirs, agency=self.agency, agent=self.other_agent,
                               name='B', email='b@t.al', message='m')
        self.assertEqual(self.kpi('leads')['total'], 1)

    def test_payload_sections(self):
        payload = self.analytics.payload(self.period)
        for key in ['property_activity', 'revenue', 'property_status', 'property_types',
                    'transaction_split', 'leads_over_time', 'lead_funnel',
                    'top_locations', 'top_viewed']:
            self.assertIn(key, payload)

    def test_payload_excludes_agency_only_sections(self):
        payload = self.analytics.payload(self.period)
        self.assertNotIn('agent_performance', payload)
        self.assertNotIn('agency_performance', payload)

    def test_sparkline_length_matches_buckets(self):
        expected = len(self.period.buckets())
        for kpi in self.analytics.kpis(self.period):
            with self.subTest(kpi=kpi['key']):
                self.assertEqual(len(kpi['spark']), expected)

    def test_pending_surfaces_incomplete_listings(self):
        labels = [str(item['label']) for item in self.analytics.pending_actions()]
        self.assertIn('prona pa koordinata', labels)

    def test_empty_agent_payload_is_safe(self):
        payload = AgentAnalytics(make_agent(self.agency, 'Dritan Alpha')).payload(self.period)
        self.assertEqual(payload['property_status']['data'], [])
        self.assertEqual(payload['top_locations']['labels'], [])


class AccountAnalyticsTests(RoleFixture):

    def setUp(self):
        super().setUp()
        self.analytics = AccountAnalytics(self.customer)

    def kpi(self, key):
        return next(item for item in self.analytics.kpis(self.period) if item['key'] == key)

    def test_kpi_keys(self):
        keys = [item['key'] for item in self.analytics.kpis(self.period)]
        self.assertEqual(keys, ['favorites', 'inquiries', 'visits', 'answered'])

    def test_favorites_are_scoped_to_the_user(self):
        Favorite.objects.create(user=self.customer, property=self.mine)
        Favorite.objects.create(user=make_customer('tjeter'), property=self.foreign)
        self.assertEqual(self.kpi('favorites')['total'], 1)

    def test_inquiries_are_scoped_to_the_user(self):
        Inquiry.objects.create(property=self.mine, agency=self.agency, agent=self.agent,
                               user=self.customer, name='B', email=self.customer.email,
                               message='m')
        Inquiry.objects.create(property=self.mine, agency=self.agency, agent=self.agent,
                               name='Anonim', email='dikush@t.al', message='m')
        self.assertEqual(self.kpi('inquiries')['total'], 1)

    def test_answered_counts_replies_only(self):
        Inquiry.objects.create(property=self.mine, agency=self.agency, user=self.customer,
                               name='B', email=self.customer.email, message='m')
        Inquiry.objects.create(property=self.mine, agency=self.agency, user=self.customer,
                               name='B', email=self.customer.email, message='m',
                               reply='Faleminderit')
        self.assertEqual(self.kpi('answered')['total'], 1)

    def test_visits_match_by_user_or_email(self):
        VisitRequest.objects.create(property=self.mine, agent=self.agent, user=self.customer,
                                    name='B', phone='069', email='')
        VisitRequest.objects.create(property=self.mine, agent=self.agent,
                                    name='B', phone='069', email=self.customer.email.upper())
        VisitRequest.objects.create(property=self.mine, agent=self.agent,
                                    name='Tjeter', phone='069', email='dikush@t.al')
        self.assertEqual(self.kpi('visits')['total'], 2)

    def test_payload_sections(self):
        payload = self.analytics.payload(self.period)
        for key in ['saved_activity', 'saved_types', 'saved_transaction',
                    'top_locations', 'lead_funnel']:
            self.assertIn(key, payload)

    def test_payload_excludes_staff_only_sections(self):
        payload = self.analytics.payload(self.period)
        for key in ['revenue', 'agent_performance', 'agency_performance', 'property_status']:
            self.assertNotIn(key, payload)

    def test_saved_activity_series_align_with_labels(self):
        Favorite.objects.create(user=self.customer, property=self.mine)
        block = self.analytics.payload(self.period)['saved_activity']
        for series in block['series']:
            self.assertEqual(len(series['data']), len(block['labels']))

    def test_top_locations_follow_saved_properties(self):
        Favorite.objects.create(user=self.customer, property=self.foreign)
        labels = self.analytics.payload(self.period)['top_locations']['labels']
        self.assertEqual(labels, ['Vlorë'])

    def test_pending_hides_zero_rows(self):
        self.assertEqual(self.analytics.pending_actions(), [])

    def test_pending_surfaces_saved_properties(self):
        Favorite.objects.create(user=self.customer, property=self.mine)
        labels = [str(item['label']) for item in self.analytics.pending_actions()]
        self.assertIn('prona të ruajtura', labels)

    def test_new_user_payload_is_safe(self):
        payload = AccountAnalytics(make_customer('i-ri')).payload(self.period)
        self.assertEqual(payload['top_locations']['labels'], [])
        self.assertEqual(payload['saved_types']['data'], [])
        self.assertTrue(all(value == 0 for value in payload['saved_activity']['series'][0]['data']))

    def test_activity_is_sorted_newest_first(self):
        Favorite.objects.create(user=self.customer, property=self.mine)
        Inquiry.objects.create(property=self.mine, agency=self.agency, user=self.customer,
                               name='B', email=self.customer.email, message='m')
        events = self.analytics.recent_activity(10)
        self.assertTrue(events)
        self.assertEqual([e['at'] for e in events], sorted((e['at'] for e in events), reverse=True))


class RoleDashboardViewTests(RoleFixture):

    def login(self, user):
        client = HttpClient()
        client.force_login(user)
        return client

    def setUp(self):
        super().setUp()
        self.as_agency = self.login(self.agency.owner)
        self.as_agent = self.login(self.agent.user)
        self.as_customer = self.login(self.customer)

    def test_every_dashboard_renders(self):
        pages = [
            (self.as_agency, 'agency:dashboard'),
            (self.as_agent, 'agent:dashboard'),
            (self.as_customer, 'account:dashboard'),
        ]
        for client, name in pages:
            with self.subTest(page=name):
                response = client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'kpi-grid')
                self.assertContains(response, 'data-dashboard')

    def test_dashboards_render_for_every_period(self):
        for client, name in [(self.as_agency, 'agency:dashboard'),
                             (self.as_agent, 'agent:dashboard'),
                             (self.as_customer, 'account:dashboard')]:
            for key, _label, _days in AgencyAnalytics.periods():
                with self.subTest(page=name, period=key):
                    response = client.get(reverse(name), {'period': key})
                    self.assertEqual(response.status_code, 200)

    def test_data_endpoints_return_json(self):
        expected = {
            'agency:dashboard_data': (self.as_agency, 'agent_performance'),
            'agent:dashboard_data': (self.as_agent, 'transaction_split'),
            'account:dashboard_data': (self.as_customer, 'saved_activity'),
        }
        for name, (client, key) in expected.items():
            with self.subTest(endpoint=name):
                response = client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Content-Type'], 'application/json')
                self.assertIn(key, response.json())

    def test_agency_endpoint_honours_metric_switches(self):
        payload = self.as_agency.get(reverse('agency:dashboard_data'), {
            'revenue_metric': 'transactions', 'agent_metric': 'volume',
        }).json()
        self.assertEqual(payload['revenue']['metric'], 'transactions')
        self.assertEqual(payload['agent_performance']['metric'], 'volume')

    def test_agent_endpoint_honours_revenue_switch(self):
        payload = self.as_agent.get(reverse('agent:dashboard_data'),
                                    {'revenue_metric': 'rentals'}).json()
        self.assertEqual(payload['revenue']['metric'], 'rentals')

    def test_roles_cannot_reach_each_others_dashboards(self):
        denied = [
            (self.as_agent, 'agency:dashboard'),
            (self.as_customer, 'agency:dashboard'),
            (self.as_agency, 'agent:dashboard'),
            (self.as_customer, 'agent:dashboard'),
        ]
        for client, name in denied:
            with self.subTest(page=name):
                self.assertEqual(client.get(reverse(name)).status_code, 403)

    def test_roles_cannot_reach_each_others_data_endpoints(self):
        denied = [
            (self.as_agent, 'agency:dashboard_data'),
            (self.as_customer, 'agency:dashboard_data'),
            (self.as_agency, 'agent:dashboard_data'),
            (self.as_customer, 'agent:dashboard_data'),
        ]
        for client, name in denied:
            with self.subTest(endpoint=name):
                self.assertEqual(client.get(reverse(name)).status_code, 403)

    def test_account_panel_is_open_to_any_authenticated_user(self):
        for client in [self.as_agency, self.as_agent, self.as_customer]:
            for name in ['account:dashboard', 'account:dashboard_data']:
                with self.subTest(page=name):
                    self.assertEqual(client.get(reverse(name)).status_code, 200)

    def test_account_panel_only_ever_shows_the_viewers_own_data(self):
        Favorite.objects.create(user=self.customer, property=self.mine)
        Favorite.objects.create(user=self.agency.owner, property=self.foreign)

        labels = self.as_agency.get(reverse('account:dashboard_data')).json()['top_locations']
        self.assertEqual(labels['labels'], ['Vlorë'])

        labels = self.as_customer.get(reverse('account:dashboard_data')).json()['top_locations']
        self.assertEqual(labels['labels'], ['Tiranë'])

    def test_superadmin_cannot_reach_agency_or_agent_panels(self):
        client = self.login(make_superadmin())
        for name in ['agency:dashboard', 'agency:dashboard_data',
                     'agent:dashboard', 'agent:dashboard_data']:
            with self.subTest(page=name):
                self.assertEqual(client.get(reverse(name)).status_code, 403)

    def test_anonymous_is_redirected_to_login(self):
        for name in ['agency:dashboard', 'agent:dashboard', 'account:dashboard',
                     'agency:dashboard_data', 'agent:dashboard_data', 'account:dashboard_data']:
            with self.subTest(page=name):
                response = HttpClient().get(reverse(name))
                self.assertEqual(response.status_code, 302)
                self.assertIn('login', response['Location'])

    def test_agency_dashboard_data_never_leaks_rival_records(self):
        Property.objects.filter(pk=self.foreign.pk).update(city='Sarandë')
        payload = self.as_agency.get(reverse('agency:dashboard_data')).json()
        self.assertNotIn('Sarandë', payload['top_locations']['labels'])

    def test_empty_dashboards_render_without_placeholders(self):
        Favorite.objects.all().delete()
        Property.objects.all().delete()

        for client, name in [(self.as_agency, 'agency:dashboard'),
                             (self.as_agent, 'agent:dashboard'),
                             (self.as_customer, 'account:dashboard')]:
            with self.subTest(page=name):
                response = client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'NaN')
                self.assertNotContains(response, 'None%')
                self.assertNotContains(response, 'undefined')
