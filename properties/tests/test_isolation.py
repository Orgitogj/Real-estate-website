from django.core.exceptions import PermissionDenied
from django.test import Client as HttpClient
from django.test import TestCase
from django.urls import reverse

from properties.services import CompanyAccessService
from properties.tests.factories import (
    make_agency,
    make_agent,
    make_client,
    make_deal,
    make_inquiry,
    make_property,
    make_superadmin,
)


class AgencyIsolationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.superadmin = make_superadmin()

        cls.alpha = make_agency('Alpha')
        cls.alpha_agent = make_agent(cls.alpha, 'Ana Alpha')
        cls.alpha_property = make_property(cls.alpha, cls.alpha_agent, title='Prona Alpha')
        cls.alpha_lead = make_inquiry(cls.alpha_property, cls.alpha, cls.alpha_agent, name='Lead Alpha')
        cls.alpha_client = make_client(cls.alpha, 'Klient Alpha')
        cls.alpha_deal = make_deal(cls.alpha, cls.alpha_client)

        cls.beta = make_agency('Beta')
        cls.beta_agent = make_agent(cls.beta, 'Beni Beta')
        cls.beta_property = make_property(cls.beta, cls.beta_agent, title='Prona Beta')
        cls.beta_lead = make_inquiry(cls.beta_property, cls.beta, cls.beta_agent, name='Lead Beta')
        cls.beta_client = make_client(cls.beta, 'Klient Beta')
        cls.beta_deal = make_deal(cls.beta, cls.beta_client)

    def test_service_querysets_are_scoped(self):
        service = CompanyAccessService(self.superadmin, self.alpha)

        self.assertEqual(list(service.properties()), [self.alpha_property])
        self.assertEqual(list(service.agents()), [self.alpha_agent])
        self.assertEqual(list(service.inquiries()), [self.alpha_lead])
        self.assertEqual(list(service.clients()), [self.alpha_client])
        self.assertEqual(list(service.deals()), [self.alpha_deal])

    def test_stats_are_scoped(self):
        alpha_stats = CompanyAccessService(self.superadmin, self.alpha).stats()
        self.assertEqual(alpha_stats['properties_total'], 1)
        self.assertEqual(alpha_stats['agents_total'], 1)
        self.assertEqual(alpha_stats['leads_total'], 1)

    def test_superadmin_workspace_never_leaks_other_agency(self):
        http = HttpClient()
        http.force_login(self.superadmin)

        response = http.get(reverse('superadmin:agency_properties', args=[self.alpha.pk]))
        self.assertContains(response, 'Prona Alpha')
        self.assertNotContains(response, 'Prona Beta')

        response = http.get(reverse('superadmin:agency_leads', args=[self.alpha.pk]))
        self.assertContains(response, 'Lead Alpha')
        self.assertNotContains(response, 'Lead Beta')

        response = http.get(reverse('superadmin:agency_clients', args=[self.alpha.pk]))
        self.assertContains(response, 'Klient Alpha')
        self.assertNotContains(response, 'Klient Beta')

    def test_export_is_scoped_to_selected_agency(self):
        http = HttpClient()
        http.force_login(self.superadmin)

        body = http.get(
            reverse('superadmin:agency_export', args=[self.alpha.pk, 'properties'])
        ).content.decode('utf-8')

        self.assertIn('Prona Alpha', body)
        self.assertNotIn('Prona Beta', body)

    def test_agency_owner_sees_only_own_data(self):
        http = HttpClient()
        http.force_login(self.alpha.owner)

        response = http.get(reverse('agency:properties'))
        self.assertContains(response, 'Prona Alpha')
        self.assertNotContains(response, 'Prona Beta')

        response = http.get(reverse('agency:leads'))
        self.assertContains(response, 'Lead Alpha')
        self.assertNotContains(response, 'Lead Beta')

    def test_agency_owner_cannot_touch_other_agency_objects_by_id(self):
        http = HttpClient()
        http.force_login(self.alpha.owner)

        self.assertEqual(
            http.get(reverse('agency:property_edit', args=[self.beta_property.pk])).status_code, 404
        )
        self.assertEqual(
            http.post(reverse('agency:property_delete', args=[self.beta_property.pk])).status_code, 404
        )
        self.assertEqual(
            http.post(reverse('agency:agent_delete', args=[self.beta_agent.pk])).status_code, 404
        )
        self.assertEqual(
            http.post(reverse('agency:client_delete', args=[self.beta_client.pk])).status_code, 404
        )
        self.assertTrue(type(self.beta_property).objects.filter(pk=self.beta_property.pk).exists())

    def test_agent_only_sees_own_listings(self):
        second_agent = make_agent(self.alpha, 'Dritan Alpha')
        other_property = make_property(self.alpha, second_agent, title='Prona e Dritanit')

        http = HttpClient()
        http.force_login(self.alpha_agent.user)

        response = http.get(reverse('agent:properties'))
        self.assertContains(response, 'Prona Alpha')
        self.assertNotContains(response, 'Prona e Dritanit')

        self.assertEqual(
            http.get(reverse('agent:property_edit', args=[other_property.pk])).status_code, 404
        )

    def test_url_id_tampering_is_blocked_for_non_superadmin(self):
        service = CompanyAccessService(self.alpha.owner, self.beta)
        with self.assertRaises(PermissionDenied):
            service.access.assert_can_view()

    def test_for_agency_pk_enforces_view_permission(self):
        service = CompanyAccessService.for_agency_pk(self.superadmin, self.beta.pk)
        self.assertEqual(service.agency, self.beta)

        with self.assertRaises(PermissionDenied):
            CompanyAccessService.for_agency_pk(self.alpha.owner, self.beta.pk)
