from django.test import Client as HttpClient
from django.test import TestCase
from django.urls import reverse

from properties.models import Property
from properties.tests.factories import make_agency, make_agent, make_customer, make_property


class PublicPageTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.agency = make_agency('Alpha')
        cls.agent = make_agent(cls.agency, 'Ana Alpha', is_active=True)
        cls.property = make_property(
            cls.agency, cls.agent, latitude=41.3275, longitude=19.8187,
        )

    def setUp(self):
        self.http = HttpClient()

    def test_all_public_pages_render(self):
        urls = [
            reverse('home'), reverse('property_list'), reverse('property_map'),
            reverse('agent_list'), reverse('agency_list'), reverse('about'),
            reverse('contact'), reverse('careers'), reverse('valuation'),
            reverse('testimonial_submit'), reverse('privacy_policy'),
            reverse('terms_of_use'), reverse('blog'),
            reverse('property_detail', args=[self.property.slug]),
            reverse('agent_detail', args=[self.agent.pk]),
            reverse('agency_detail', args=[self.agency.slug]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.http.get(url).status_code, 200)

    def test_property_detail_increments_views(self):
        before = self.property.views_count
        self.http.get(reverse('property_detail', args=[self.property.slug]))
        self.property.refresh_from_db()
        self.assertEqual(self.property.views_count, before + 1)

    def test_map_data_returns_geolocated_markers(self):
        response = self.http.get(reverse('property_map_data'))
        markers = response.json()['markers']
        self.assertEqual(len(markers), 1)
        self.assertEqual(markers[0]['id'], self.property.pk)
        self.assertIn('lat', markers[0])
        self.assertIn('lng', markers[0])

    def test_search_page_reports_empty_state(self):
        response = self.http.get(reverse('property_list'), {'city': 'Qytet-Inekzistent'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Asnjë pronë nuk u gjet')

    def test_invalid_filters_do_not_crash(self):
        response = self.http.get(reverse('property_list'), {
            'min_price': "'; DROP TABLE properties_property; --",
            'bedrooms': 'NaN', 'sort': '../../etc/passwd', 'bbox': 'x,y,z',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Property.objects.exists())

    def test_missing_property_returns_404(self):
        self.assertEqual(self.http.get('/prona/nuk-ekziston/').status_code, 404)


class AuthFlowTests(TestCase):

    def setUp(self):
        self.http = HttpClient()

    def test_registration_creates_customer_and_logs_in(self):
        response = self.http.post(reverse('account:register'), {
            'first_name': 'Ana', 'last_name': 'Testi',
            'email': 'ana@test.al', 'phone': '0690000000',
            'password': 'fjalekalim123', 'password2': 'fjalekalim123',
            'terms': 'on',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('account:dashboard'))
        self.assertEqual(self.http.get(reverse('account:dashboard')).status_code, 200)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.http.post(reverse('account:register'), {
            'first_name': 'Ana', 'last_name': 'Testi', 'email': 'ana@test.al',
            'password': 'fjalekalim123', 'password2': 'tjeter123', 'terms': 'on',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'nuk përputhen')

    def test_login_redirects_by_role(self):
        agency = make_agency('Alpha')
        agent = make_agent(agency, 'Ana Alpha', is_active=True)
        customer = make_customer()

        cases = [
            (agency.owner.username, reverse('agency:dashboard')),
            (agent.user.username, reverse('agent:dashboard')),
            (customer.username, reverse('account:dashboard')),
        ]
        for username, expected in cases:
            with self.subTest(username=username):
                http = HttpClient()
                response = http.post(reverse('account:login'), {
                    'username': username, 'password': 'pass12345',
                })
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response['Location'], expected)

    def test_role_cannot_enter_another_dashboard(self):
        agency = make_agency('Alpha')
        customer = make_customer()

        http = HttpClient()
        http.force_login(customer)
        self.assertEqual(http.get(reverse('agency:dashboard')).status_code, 403)
        self.assertEqual(http.get(reverse('superadmin:dashboard')).status_code, 403)

        http = HttpClient()
        http.force_login(agency.owner)
        self.assertEqual(http.get(reverse('superadmin:dashboard')).status_code, 403)
