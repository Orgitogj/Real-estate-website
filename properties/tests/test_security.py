"""Regression tests for the hardening pass.

Each test here maps to a weakness that was live before: unrestricted uploads,
visit history keyed on an unverified email, GET logout, unthrottled login, CSV
formula injection, and passwords that skipped AUTH_PASSWORD_VALIDATORS.
"""

import io

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client as HttpClient
from django.test import TestCase, override_settings
from django.urls import reverse

from properties.forms import PropertyForm, RegisterForm
from properties.models import VisitRequest
from properties.services.exports import _safe_cell
from properties.tests.factories import (
    make_agency, make_agent, make_customer, make_property,
)
from properties.validators import validate_image_upload


def png_bytes():
    """Smallest valid 1x1 PNG."""
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', (1, 1), (200, 160, 40)).save(buffer, format='PNG')
    return buffer.getvalue()


class UploadValidationTests(TestCase):

    def test_real_png_is_accepted(self):
        upload = SimpleUploadedFile('photo.png', png_bytes(), content_type='image/png')
        self.assertIs(validate_image_upload(upload), upload)

    def test_html_disguised_as_png_is_rejected(self):
        upload = SimpleUploadedFile(
            'evil.png', b'<html><script>alert(1)</script></html>', content_type='image/png',
        )
        with self.assertRaises(ValidationError):
            validate_image_upload(upload)

    def test_svg_is_rejected(self):
        upload = SimpleUploadedFile(
            'evil.svg',
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            content_type='image/svg+xml',
        )
        with self.assertRaises(ValidationError):
            validate_image_upload(upload)

    def test_oversized_image_is_rejected(self):
        upload = SimpleUploadedFile('big.png', png_bytes(), content_type='image/png')
        upload.size = 9 * 1024 * 1024
        with self.assertRaises(ValidationError):
            validate_image_upload(upload)

    def test_gallery_field_rejects_non_image(self):
        form = PropertyForm(
            data={
                'title': 'Test', 'transaction': 'sale', 'type': 'apartment',
                'status': 'available', 'price': '100000', 'currency': 'EUR',
                'location': 'Rruga', 'city': 'Tirane', 'area_m2': '80',
            },
            files={'gallery': [SimpleUploadedFile('x.png', b'not-an-image')]},
        )
        self.assertFalse(form.is_valid())
        self.assertIn('gallery', form.errors)


class VisitRequestPrivacyTests(TestCase):
    """Visit history must key on the account, not on an unverified email."""

    @classmethod
    def setUpTestData(cls):
        cls.agency = make_agency('Alpha')
        cls.agent = make_agent(cls.agency, 'Ana Alpha', is_active=True)
        cls.property = make_property(cls.agency, cls.agent)

        cls.victim = make_customer('viktima')
        cls.attacker = make_customer('sulmuesi')

        cls.victim_visit = VisitRequest.objects.create(
            property=cls.property, agent=cls.agent, user=cls.victim,
            name='Viktima', phone='0690000009', email=cls.victim.email,
            message='Numri im personal',
        )

    def test_owner_sees_their_own_visit(self):
        http = HttpClient()
        http.force_login(self.victim)
        response = http.get(reverse('account:visits'))
        self.assertEqual(list(response.context['visits']), [self.victim_visit])

    def test_attacker_with_matching_email_sees_nothing(self):
        self.attacker.email = self.victim.email
        self.attacker.save(update_fields=['email'])

        http = HttpClient()
        http.force_login(self.attacker)
        response = http.get(reverse('account:visits'))
        self.assertNotContains(response, 'Numri im personal')
        self.assertEqual(list(response.context['visits']), [])


class LogoutMethodTests(TestCase):

    def test_logout_rejects_get(self):
        http = HttpClient()
        http.force_login(make_customer('dilja'))
        self.assertEqual(http.get(reverse('account:logout')).status_code, 405)

    def test_logout_accepts_post(self):
        http = HttpClient()
        http.force_login(make_customer('dilja2'))
        response = http.post(reverse('account:logout'))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', http.session)


@override_settings(RATELIMIT_ENABLED=True, RATELIMIT_LOGIN=(3, 300))
class RateLimitTests(TestCase):

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_repeated_bad_logins_are_throttled(self):
        http = HttpClient()
        url = reverse('account:login')
        payload = {'username': 'nobody@t.al', 'password': 'wrong-guess'}

        for _ in range(3):
            self.assertEqual(http.post(url, payload).status_code, 200)

        self.assertEqual(http.post(url, payload).status_code, 429)

    def test_get_requests_are_not_throttled(self):
        http = HttpClient()
        url = reverse('account:login')
        for _ in range(10):
            self.assertEqual(http.get(url).status_code, 200)


class CsvInjectionTests(TestCase):

    def test_formula_prefixes_are_neutralised(self):
        for payload in ('=1+1', '+1', '-1', '@SUM(A1)', '\tx', '\rx'):
            self.assertTrue(_safe_cell(payload).startswith("'"), payload)

    def test_ordinary_values_are_untouched(self):
        self.assertEqual(_safe_cell('Arben Hoxha'), 'Arben Hoxha')
        self.assertEqual(_safe_cell(1234), 1234)
        self.assertEqual(_safe_cell(None), '')


class PasswordPolicyTests(TestCase):

    def _payload(self, password):
        return {
            'first_name': 'Ana', 'last_name': 'Hoxha', 'email': 'ana@shembull.al',
            'phone': '0690000000', 'password': password, 'password2': password,
            'terms': 'on',
        }

    def test_common_password_is_rejected(self):
        form = RegisterForm(data=self._payload('password123'))
        self.assertFalse(form.is_valid())
        self.assertIn('password', form.errors)

    def test_all_numeric_password_is_rejected(self):
        form = RegisterForm(data=self._payload('12345678'))
        self.assertFalse(form.is_valid())
        self.assertIn('password', form.errors)

    def test_strong_password_is_accepted(self):
        form = RegisterForm(data=self._payload('Vlore-Detit-92xk'))
        self.assertTrue(form.is_valid(), form.errors)


class SecurityHeaderTests(TestCase):

    def test_csp_is_sent(self):
        response = HttpClient().get(reverse('home'))
        csp = response.get('Content-Security-Policy', '')
        self.assertIn("default-src 'self'", csp)
        self.assertIn("object-src 'none'", csp)
        self.assertIn("frame-ancestors 'none'", csp)

    def test_permissions_policy_is_sent(self):
        response = HttpClient().get(reverse('home'))
        self.assertIn('camera=()', response.get('Permissions-Policy', ''))


class OpenRedirectTests(TestCase):

    def test_login_ignores_offsite_next(self):
        user = make_customer('rd')
        http = HttpClient()
        evil = 'https://evil.example.com/steal'
        response = http.post(
            reverse('account:login') + '?next=' + evil,
            {'username': user.username, 'password': 'pass12345', 'next': evil},
        )
        self.assertEqual(response.status_code, 302, 'login should have succeeded')
        self.assertNotIn('evil.example.com', response['Location'])

    def test_favorite_toggle_login_redirect_uses_a_real_url(self):
        agency = make_agency('Redirect Co')
        prop = make_property(agency, make_agent(agency, 'Rd Agent'))

        response = HttpClient().post(reverse('account:favorite_toggle', args=[prop.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            response['Location'].startswith(reverse('account:login')),
            response['Location'],
        )
        self.assertEqual(HttpClient().get(response['Location']).status_code, 200)


class SeoTests(TestCase):

    def test_canonical_and_hreflang_present(self):
        html = HttpClient().get(reverse('home')).content.decode()
        self.assertIn('rel="canonical"', html)
        self.assertIn('hreflang="en"', html)
        self.assertIn('hreflang="sq"', html)
        self.assertIn('hreflang="x-default"', html)
        self.assertIn('og:title', html)

    def test_skip_link_present(self):
        html = HttpClient().get(reverse('home')).content.decode()
        self.assertIn('class="skip-link"', html)
        self.assertIn('id="main-content"', html)
