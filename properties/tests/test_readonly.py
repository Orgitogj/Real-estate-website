from django.test import Client as HttpClient
from django.test import TestCase
from django.urls import reverse

from properties.models import Agency, Agent, Client, Deal, Inquiry, Meeting, Property
from properties.tests.factories import (
    make_agency,
    make_agent,
    make_client,
    make_deal,
    make_inquiry,
    make_property,
    make_superadmin,
)

UNSAFE_METHODS = ('post', 'put', 'patch', 'delete')


class SuperAdminReadOnlyTests(TestCase):

    def setUp(self):
        self.superadmin = make_superadmin()
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.property = make_property(self.agency, self.agent, title='Origjinali')
        self.lead = make_inquiry(self.property, self.agency, self.agent)
        self.client_record = make_client(self.agency)
        self.deal = make_deal(self.agency, self.client_record)
        self.meeting = Meeting.objects.create(
            agency=self.agency, title='Takim', date='2030-01-01', time='10:00',
        )

        self.http = HttpClient()
        self.http.force_login(self.superadmin)

    def agency_mutation_urls(self):
        return [
            reverse('agency:property_add'),
            reverse('agency:property_edit', args=[self.property.pk]),
            reverse('agency:property_delete', args=[self.property.pk]),
            reverse('agency:property_featured', args=[self.property.pk]),
            reverse('agency:agent_add'),
            reverse('agency:agent_edit', args=[self.agent.pk]),
            reverse('agency:agent_toggle', args=[self.agent.pk]),
            reverse('agency:agent_delete', args=[self.agent.pk]),
            reverse('agency:lead_reply', args=[self.lead.pk]),
            reverse('agency:lead_status', args=[self.lead.pk]),
            reverse('agency:lead_delete', args=[self.lead.pk]),
            reverse('agency:client_add'),
            reverse('agency:client_edit', args=[self.client_record.pk]),
            reverse('agency:client_delete', args=[self.client_record.pk]),
            reverse('agency:meeting_add'),
            reverse('agency:meeting_edit', args=[self.meeting.pk]),
            reverse('agency:meeting_toggle', args=[self.meeting.pk]),
            reverse('agency:meeting_delete', args=[self.meeting.pk]),
            reverse('agency:deal_add'),
            reverse('agency:deal_edit', args=[self.deal.pk]),
            reverse('agency:deal_delete', args=[self.deal.pk]),
            reverse('agency:account'),
        ]

    def test_superadmin_cannot_reach_agency_mutation_endpoints(self):
        for url in self.agency_mutation_urls():
            for method in UNSAFE_METHODS:
                with self.subTest(url=url, method=method):
                    response = getattr(self.http, method)(url, {'title': 'Hacked'})
                    self.assertEqual(
                        response.status_code, 403,
                        f'{method.upper()} {url} returned {response.status_code}, expected 403',
                    )

    def test_superadmin_cannot_reach_agency_read_pages(self):
        for url in [reverse('agency:dashboard'), reverse('agency:properties'),
                    reverse('agency:agents'), reverse('agency:leads')]:
            with self.subTest(url=url):
                self.assertEqual(self.http.get(url).status_code, 403)

    def test_database_is_unchanged_after_attack(self):
        before = {
            'property_title': self.property.title,
            'property_price': self.property.price,
            'agent_active': self.agent.is_active,
            'agency_name': self.agency.name,
            'lead_status': self.lead.status,
            'properties': Property.objects.count(),
            'agents': Agent.objects.count(),
            'clients': Client.objects.count(),
            'deals': Deal.objects.count(),
            'meetings': Meeting.objects.count(),
            'leads': Inquiry.objects.count(),
        }

        payload = {
            'title': 'Hacked', 'price': '1', 'name': 'Hacked', 'status': 'closed',
            'is_active': '0', 'reply': 'x', 'form_type': 'profile',
        }
        for url in self.agency_mutation_urls():
            for method in UNSAFE_METHODS:
                getattr(self.http, method)(url, payload)

        self.property.refresh_from_db()
        self.agent.refresh_from_db()
        self.agency.refresh_from_db()
        self.lead.refresh_from_db()

        self.assertEqual(self.property.title, before['property_title'])
        self.assertEqual(self.property.price, before['property_price'])
        self.assertEqual(self.agent.is_active, before['agent_active'])
        self.assertEqual(self.agency.name, before['agency_name'])
        self.assertEqual(self.lead.status, before['lead_status'])
        self.assertEqual(Property.objects.count(), before['properties'])
        self.assertEqual(Agent.objects.count(), before['agents'])
        self.assertEqual(Client.objects.count(), before['clients'])
        self.assertEqual(Deal.objects.count(), before['deals'])
        self.assertEqual(Meeting.objects.count(), before['meetings'])
        self.assertEqual(Inquiry.objects.count(), before['leads'])

    def test_workspace_pages_reject_unsafe_methods(self):
        workspace_urls = [
            reverse('superadmin:agency_overview', args=[self.agency.pk]),
            reverse('superadmin:agency_properties', args=[self.agency.pk]),
            reverse('superadmin:agency_agents', args=[self.agency.pk]),
            reverse('superadmin:agency_leads', args=[self.agency.pk]),
            reverse('superadmin:agency_visits', args=[self.agency.pk]),
            reverse('superadmin:agency_valuations', args=[self.agency.pk]),
            reverse('superadmin:agency_clients', args=[self.agency.pk]),
            reverse('superadmin:agency_deals', args=[self.agency.pk]),
            reverse('superadmin:agency_reports', args=[self.agency.pk]),
            reverse('superadmin:agency_export', args=[self.agency.pk, 'properties']),
        ]
        for url in workspace_urls:
            with self.subTest(url=url):
                self.assertEqual(self.http.get(url).status_code, 200)
                for method in UNSAFE_METHODS:
                    self.assertEqual(getattr(self.http, method)(url).status_code, 403)

    def test_workspace_marks_context_readonly(self):
        response = self.http.get(reverse('superadmin:agency_overview', args=[self.agency.pk]))
        self.assertTrue(response.context['is_readonly'])
        self.assertFalse(response.context['access'].can_modify)
        self.assertTrue(response.context['access'].can_export)
        self.assertContains(response, 'readonly-banner')
        self.assertContains(response, 'Read-Only')

    def test_readonly_actions_are_rendered_disabled(self):
        response = self.http.get(reverse('superadmin:agency_agents', args=[self.agency.pk]))
        self.assertContains(response, 'read-only-action')

    def test_export_is_allowed_and_scoped(self):
        response = self.http.get(
            reverse('superadmin:agency_export', args=[self.agency.pk, 'properties'])
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        self.assertIn(self.property.title, response.content.decode('utf-8'))


class AgencyOwnerStillHasFullAccessTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.property = make_property(self.agency, self.agent, title='Origjinali')

        self.http = HttpClient()
        self.http.force_login(self.agency.owner)

    def test_owner_dashboard_is_not_readonly(self):
        response = self.http.get(reverse('agency:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_readonly'])
        self.assertTrue(response.context['access'].can_modify)

    def test_owner_can_toggle_agent(self):
        response = self.http.post(reverse('agency:agent_toggle', args=[self.agent.pk]))
        self.assertEqual(response.status_code, 302)
        self.agent.refresh_from_db()
        self.assertFalse(self.agent.is_active)

    def test_owner_can_delete_own_property(self):
        response = self.http.post(reverse('agency:property_delete', args=[self.property.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Property.objects.filter(pk=self.property.pk).exists())

    def test_owner_can_update_agency_profile(self):
        response = self.http.post(reverse('agency:account'), {
            'form_type': 'profile',
            'name': 'Alpha e re',
            'nipt': self.agency.nipt,
            'email': self.agency.email,
            'phone': '0691111111',
            'address': 'Rruga X',
            'city': 'Tiranë',
            'description': 'Përshkrim',
            'website': '', 'facebook': '', 'instagram': '', 'linkedin': '',
        })
        self.assertEqual(response.status_code, 302)
        self.agency.refresh_from_db()
        self.assertEqual(self.agency.name, 'Alpha e re')


class AnonymousAccessTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')

    def test_anonymous_is_redirected_to_login(self):
        for url in [reverse('agency:dashboard'), reverse('agent:dashboard'),
                    reverse('account:dashboard'), reverse('superadmin:dashboard')]:
            with self.subTest(url=url):
                response = HttpClient().get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn('login', response['Location'])

    def test_anonymous_cannot_post_to_agency_endpoints(self):
        response = HttpClient().post(reverse('agency:property_add'), {'title': 'x'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Agency.objects.count(), 1)
