from datetime import timedelta

from django.test import Client as HttpClient
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from properties.models import Agency, Deal, Inquiry, Property
from properties.services import AnalyticsService, Period
from properties.tests.factories import (
    make_agency,
    make_agent,
    make_client,
    make_customer,
    make_property,
    make_superadmin,
)


def backdate(model, pk, field, days_ago):
    moment = timezone.now() - timedelta(days=days_ago)
    model.objects.filter(pk=pk).update(**{field: moment})


class PeriodTests(TestCase):

    def resolve(self, **params):
        return Period.resolve(RequestFactory().get('/', params))

    def test_default_is_thirty_days(self):
        period = self.resolve()
        self.assertEqual(period.key, '30d')
        self.assertEqual(period.days, 30)

    def test_unknown_period_falls_back(self):
        self.assertEqual(self.resolve(period='../etc/passwd').key, '30d')
        self.assertEqual(self.resolve(period='9000y').key, '30d')

    def test_each_preset_resolves(self):
        for key, _label, days in AnalyticsService.periods():
            with self.subTest(key=key):
                period = self.resolve(period=key)
                self.assertEqual(period.key, key)
                self.assertEqual(period.days, days)

    def test_custom_range(self):
        period = self.resolve(period='custom', **{'from': '2026-01-01', 'to': '2026-01-31'})
        self.assertEqual(period.key, 'custom')
        self.assertEqual(period.days, 31)

    def test_invalid_custom_range_falls_back(self):
        self.assertEqual(self.resolve(period='custom', **{'from': 'x', 'to': 'y'}).key, '30d')
        self.assertEqual(
            self.resolve(period='custom', **{'from': '2026-05-01', 'to': '2026-01-01'}).key, '30d'
        )

    def test_bucket_granularity(self):
        self.assertEqual(self.resolve(period='7d').bucket, 'day')
        self.assertEqual(self.resolve(period='30d').bucket, 'day')
        self.assertEqual(self.resolve(period='3m').bucket, 'week')
        self.assertEqual(self.resolve(period='12m').bucket, 'month')

    def test_previous_period_is_adjacent_and_equal_length(self):
        period = self.resolve(period='30d')
        previous = period.previous
        self.assertEqual(previous.days, period.days)
        self.assertEqual(previous.end, period.start - timedelta(days=1))

    def test_buckets_cover_the_whole_span(self):
        period = self.resolve(period='7d')
        self.assertEqual(len(period.buckets()), 7)


class KpiTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.period = Period.resolve(RequestFactory().get('/', {'period': '30d'}))

    def kpi(self, key):
        return next(k for k in AnalyticsService.kpis(self.period) if k['key'] == key)

    def test_all_kpis_present(self):
        keys = [k['key'] for k in AnalyticsService.kpis(self.period)]
        self.assertEqual(keys, ['agencies', 'properties', 'users', 'deals', 'volume'])

    def test_kpi_counts_only_current_period(self):
        make_property(self.agency, self.agent)
        old = make_property(self.agency, self.agent, title='E vjeter')
        backdate(Property, old.pk, 'created_at', 200)

        kpi = self.kpi('properties')
        self.assertEqual(kpi['total'], 2)
        self.assertEqual(kpi['new'], 1)

    def test_growth_is_measured_against_previous_period(self):
        for index in range(4):
            prop = make_property(self.agency, self.agent, title=f'Now {index}')
            backdate(Property, prop.pk, 'created_at', 5)
        for index in range(2):
            prop = make_property(self.agency, self.agent, title=f'Before {index}')
            backdate(Property, prop.pk, 'created_at', 40)

        self.assertEqual(self.kpi('properties')['delta'], 100.0)

    def test_decline_is_reported_as_negative(self):
        prop = make_property(self.agency, self.agent, title='Now')
        backdate(Property, prop.pk, 'created_at', 5)
        for index in range(4):
            old = make_property(self.agency, self.agent, title=f'Before {index}')
            backdate(Property, old.pk, 'created_at', 40)

        self.assertLess(self.kpi('properties')['delta'], 0)

    def test_no_data_yields_zero_not_nan(self):
        for kpi in AnalyticsService.kpis(self.period):
            self.assertIsInstance(kpi['delta'], float)
            self.assertNotIn(kpi['delta'], [float('inf'), float('-inf')])

    def test_sparkline_length_matches_buckets(self):
        expected = len(self.period.buckets())
        for kpi in AnalyticsService.kpis(self.period):
            self.assertEqual(len(kpi['spark']), expected)

    def test_volume_sums_deal_prices(self):
        client = make_client(self.agency)
        Deal.objects.create(agency=self.agency, client=client, price=120000, paid=0)
        Deal.objects.create(agency=self.agency, client=client, price=80000, paid=0)
        self.assertEqual(self.kpi('volume')['total'], 200000)


class ChartPayloadTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.period = Period.resolve(RequestFactory().get('/', {'period': '30d'}))

    def test_payload_has_every_section(self):
        payload = AnalyticsService.payload(self.period)
        for key in ['property_activity', 'revenue', 'property_status', 'property_types',
                    'agency_performance', 'user_growth', 'top_locations']:
            self.assertIn(key, payload)

    def test_series_align_with_labels(self):
        make_property(self.agency, self.agent)
        payload = AnalyticsService.payload(self.period)

        for key in ['property_activity', 'revenue', 'user_growth']:
            block = payload[key]
            for series in block['series']:
                self.assertEqual(len(series['data']), len(block['labels']))

    def test_empty_database_returns_zeroes_not_errors(self):
        payload = AnalyticsService.payload(self.period)
        self.assertEqual(payload['property_status']['data'], [])
        self.assertEqual(payload['top_locations']['labels'], [])
        self.assertTrue(all(v == 0 for v in payload['revenue']['series'][0]['data']))

    def test_property_status_distribution(self):
        make_property(self.agency, self.agent, status='available')
        make_property(self.agency, self.agent, status='sold', title='B')
        make_property(self.agency, self.agent, status='sold', title='C')

        status = AnalyticsService.property_status()
        self.assertEqual(status['total'], 3)
        self.assertEqual(dict(zip(status['labels'], status['data']))['Shitur'], 2)

    def test_top_locations_ordered_by_volume(self):
        for index in range(3):
            make_property(self.agency, self.agent, city='Tiranë', title=f'T{index}')
        make_property(self.agency, self.agent, city='Vlorë', title='V')

        locations = AnalyticsService.top_locations()
        self.assertEqual(locations['labels'][0], 'Tiranë')
        self.assertEqual(locations['data'][0], 3)

    def test_agency_performance_metrics(self):
        make_property(self.agency, self.agent)
        beta = make_agency('Beta')
        beta_agent = make_agent(beta, 'Beni Beta')
        for index in range(3):
            make_property(beta, beta_agent, title=f'B{index}')

        result = AnalyticsService.agency_performance('properties')
        self.assertEqual(result['labels'][0], 'Beta')
        self.assertEqual(result['data'][0], 3)

    def test_agency_performance_rejects_unknown_metric(self):
        result = AnalyticsService.agency_performance('__proto__')
        self.assertEqual(result['metric'], 'properties')

    def test_revenue_metric_switching(self):
        client = make_client(self.agency)
        Deal.objects.create(agency=self.agency, client=client, price=1000, paid=0,
                            type=Deal.TYPE_SALE)
        Deal.objects.create(agency=self.agency, client=client, price=500, paid=0,
                            type=Deal.TYPE_RENT)

        self.assertTrue(AnalyticsService.revenue(self.period, 'volume')['money'])
        self.assertEqual(sum(AnalyticsService.revenue(self.period, 'volume')['series'][0]['data']), 1500)
        self.assertEqual(sum(AnalyticsService.revenue(self.period, 'transactions')['series'][0]['data']), 2)
        self.assertEqual(sum(AnalyticsService.revenue(self.period, 'sales')['series'][0]['data']), 1)
        self.assertEqual(sum(AnalyticsService.revenue(self.period, 'rentals')['series'][0]['data']), 1)

    def test_unknown_revenue_metric_falls_back_to_volume(self):
        self.assertEqual(AnalyticsService.revenue(self.period, 'nonsense')['metric'], 'volume')


class PendingAndActivityTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')

    def test_pending_hides_zero_rows(self):
        self.assertEqual(AnalyticsService.pending_actions(), [])

    def test_pending_surfaces_new_inquiries(self):
        prop = make_property(self.agency, self.agent)
        Inquiry.objects.create(
            property=prop, agency=self.agency, agent=self.agent,
            name='Klient', email='k@test.al', message='Interesim',
        )
        labels = [str(item['label']) for item in AnalyticsService.pending_actions()]
        self.assertIn('kërkesa të reja', labels)

    def test_pending_surfaces_suspended_agencies(self):
        Agency.objects.filter(pk=self.agency.pk).update(is_active=False)
        labels = [str(item['label']) for item in AnalyticsService.pending_actions()]
        self.assertIn('agjenci të pezulluara', labels)

    def test_activity_is_sorted_newest_first(self):
        make_property(self.agency, self.agent, title='E para')
        make_property(self.agency, self.agent, title='E dyta')

        events = AnalyticsService.recent_activity(10)
        self.assertTrue(events)
        timestamps = [event['at'] for event in events]
        self.assertEqual(timestamps, sorted(timestamps, reverse=True))

    def test_activity_respects_limit(self):
        for index in range(12):
            make_property(self.agency, self.agent, title=f'P{index}')
        self.assertEqual(len(AnalyticsService.recent_activity(5)), 5)


class DashboardViewTests(TestCase):

    def setUp(self):
        self.superadmin = make_superadmin()
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        make_property(self.agency, self.agent)

        self.http = HttpClient()
        self.http.force_login(self.superadmin)

    def test_dashboard_renders(self):
        response = self.http.get(reverse('superadmin:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'chart-activity')
        self.assertContains(response, 'kpi-grid')

    def test_dashboard_renders_for_every_period(self):
        for key, _label, _days in AnalyticsService.periods():
            with self.subTest(period=key):
                response = self.http.get(reverse('superadmin:dashboard'), {'period': key})
                self.assertEqual(response.status_code, 200)

    def test_data_endpoint_returns_json(self):
        response = self.http.get(reverse('superadmin:dashboard_data'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertIn('property_activity', response.json())

    def test_data_endpoint_honours_metric_switches(self):
        response = self.http.get(reverse('superadmin:dashboard_data'), {
            'revenue_metric': 'transactions', 'agency_metric': 'volume',
        })
        payload = response.json()
        self.assertEqual(payload['revenue']['metric'], 'transactions')
        self.assertEqual(payload['agency_performance']['metric'], 'volume')

    def test_data_endpoint_is_read_only(self):
        for method in ('post', 'put', 'patch', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.http, method)(reverse('superadmin:dashboard_data'))
                self.assertEqual(response.status_code, 403)

    def test_dashboard_is_read_only(self):
        for method in ('post', 'put', 'patch', 'delete'):
            with self.subTest(method=method):
                self.assertEqual(
                    getattr(self.http, method)(reverse('superadmin:dashboard')).status_code, 403
                )

    def test_other_roles_are_denied(self):
        for user in [self.agency.owner, make_customer()]:
            client = HttpClient()
            client.force_login(user)
            with self.subTest(user=user.username):
                self.assertEqual(client.get(reverse('superadmin:dashboard')).status_code, 403)
                self.assertEqual(client.get(reverse('superadmin:dashboard_data')).status_code, 403)

    def test_anonymous_is_redirected(self):
        response = HttpClient().get(reverse('superadmin:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response['Location'])

    def test_empty_platform_renders_without_errors(self):
        Property.objects.all().delete()
        Agency.objects.all().delete()

        response = self.http.get(reverse('superadmin:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'NaN')
        self.assertNotContains(response, 'None%')
