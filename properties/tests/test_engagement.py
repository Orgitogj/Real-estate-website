from django.core import mail
from django.test import Client as HttpClient
from django.test import TestCase
from django.urls import reverse

from properties.models import Favorite, Inquiry, VisitRequest
from properties.services import FavoriteService
from properties.tests.factories import make_agency, make_agent, make_customer, make_property


class FavoriteTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.property = make_property(self.agency, self.agent)
        self.customer = make_customer()
        self.http = HttpClient()

    def test_anonymous_toggle_returns_401_for_ajax(self):
        response = self.http.post(
            reverse('account:favorite_toggle', args=[self.property.pk]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json()['authenticated'])
        self.assertEqual(Favorite.objects.count(), 0)

    def test_toggle_adds_then_removes(self):
        self.http.force_login(self.customer)
        url = reverse('account:favorite_toggle', args=[self.property.pk])

        response = self.http.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(response.json()['favorited'])
        self.assertEqual(response.json()['count'], 1)
        self.assertTrue(Favorite.objects.filter(user=self.customer, property=self.property).exists())

        response = self.http.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertFalse(response.json()['favorited'])
        self.assertEqual(Favorite.objects.count(), 0)

    def test_favorite_is_unique_per_user_and_property(self):
        FavoriteService.add(self.customer, self.property)
        FavoriteService.add(self.customer, self.property)
        self.assertEqual(Favorite.objects.count(), 1)

    def test_favorites_page_shows_only_own_saves(self):
        other = make_customer('tjeter')
        second = make_property(self.agency, self.agent, title='Prona e dyte')

        FavoriteService.add(self.customer, self.property)
        FavoriteService.add(other, second)

        self.http.force_login(self.customer)
        response = self.http.get(reverse('account:favorites'))
        self.assertContains(response, self.property.title)
        self.assertNotContains(response, 'Prona e dyte')

    def test_remove_enforces_ownership(self):
        other = make_customer('tjeter')
        FavoriteService.add(other, self.property)

        self.http.force_login(self.customer)
        self.http.post(reverse('account:favorite_remove', args=[self.property.pk]))
        self.assertTrue(Favorite.objects.filter(user=other, property=self.property).exists())


class InquiryTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.property = make_property(self.agency, self.agent)
        self.http = HttpClient()

    def test_valid_inquiry_creates_lead_and_links_ownership(self):
        response = self.http.post(
            reverse('property_inquiry', args=[self.property.slug]),
            {
                'name': 'Klienti Test',
                'email': 'klient@test.al',
                'phone': '0690000000',
                'message': 'Dua ta shoh këtë pronë sa më shpejt.',
            },
        )
        self.assertEqual(response.status_code, 302)

        lead = Inquiry.objects.get()
        self.assertEqual(lead.property, self.property)
        self.assertEqual(lead.agent, self.agent)
        self.assertEqual(lead.agency, self.agency)
        self.assertEqual(lead.status, Inquiry.STATUS_NEW)

    def test_invalid_inquiry_is_rejected(self):
        response = self.http.post(
            reverse('property_inquiry', args=[self.property.slug]),
            {'name': 'A', 'email': 'jo-email', 'message': 'shkurt'},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_honeypot_blocks_spam(self):
        self.http.post(
            reverse('property_inquiry', args=[self.property.slug]),
            {
                'name': 'Spam Bot', 'email': 'spam@test.al',
                'message': 'Blej tani me çmim të lirë!!!', 'website': 'http://spam',
            },
        )
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_logged_in_user_is_attached_to_lead(self):
        customer = make_customer()
        self.http.force_login(customer)
        self.http.post(
            reverse('property_inquiry', args=[self.property.slug]),
            {
                'name': 'Klienti Test', 'email': 'klient@test.al',
                'phone': '0690000000', 'message': 'Dua ta shoh këtë pronë.',
            },
        )
        self.assertEqual(Inquiry.objects.get().user, customer)

    def test_notification_email_is_sent(self):
        mail.outbox = []
        self.http.post(
            reverse('property_inquiry', args=[self.property.slug]),
            {
                'name': 'Klienti Test', 'email': 'klient@test.al',
                'phone': '0690000000', 'message': 'Dua ta shoh këtë pronë.',
            },
        )
        self.assertGreaterEqual(len(mail.outbox), 1)


class VisitRequestTests(TestCase):

    def setUp(self):
        self.agency = make_agency('Alpha')
        self.agent = make_agent(self.agency, 'Ana Alpha')
        self.property = make_property(self.agency, self.agent)
        self.http = HttpClient()

    def test_visit_request_is_created(self):
        response = self.http.post(
            reverse('visit_request', args=[self.property.slug]),
            {'name': 'Klienti Test', 'phone': '0690000000', 'email': 'k@test.al'},
        )
        self.assertEqual(response.status_code, 302)

        visit = VisitRequest.objects.get()
        self.assertEqual(visit.property, self.property)
        self.assertEqual(visit.agent, self.agent)
        self.assertEqual(visit.status, 'pending')

    def test_agent_can_answer_visit(self):
        self.agent.is_active = True
        self.agent.save(update_fields=['is_active'])
        visit = VisitRequest.objects.create(
            property=self.property, agent=self.agent,
            name='Klienti', phone='0690000000', email='k@test.al',
        )

        self.http.force_login(self.agent.user)
        response = self.http.post(
            reverse('agent:visit_action', args=[visit.pk, 'confirm']), {'reply': 'Ju pres.'}
        )
        self.assertEqual(response.status_code, 302)

        visit.refresh_from_db()
        self.assertEqual(visit.status, 'confirmed')
        self.assertEqual(visit.reply, 'Ju pres.')
        self.assertIsNotNone(visit.replied_at)

    def test_agent_cannot_answer_another_agents_visit(self):
        other_agent = make_agent(self.agency, 'Beni Alpha', is_active=True)
        visit = VisitRequest.objects.create(
            property=self.property, agent=self.agent,
            name='Klienti', phone='0690000000',
        )

        self.http.force_login(other_agent.user)
        response = self.http.post(reverse('agent:visit_action', args=[visit.pk, 'confirm']))
        self.assertEqual(response.status_code, 404)

        visit.refresh_from_db()
        self.assertEqual(visit.status, 'pending')
