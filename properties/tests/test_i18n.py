import re

from django.test import Client as HttpClient
from django.test import TestCase
from django.urls import get_resolver, reverse
from django.utils import translation


def page_title(response):
    match = re.search(r'<title>(.*?)</title>', response.content.decode(), re.S)
    return match.group(1).strip() if match else ''


class LanguageUrlTests(TestCase):

    def test_set_language_name_is_not_duplicated(self):
        matches = get_resolver().reverse_dict.getlist('set_language')
        self.assertEqual(len(matches), 1)

    def test_set_language_resolves_to_project_view(self):
        self.assertEqual(reverse('set_language'), '/i18n/setlang/')

    def test_get_is_rejected(self):
        self.assertEqual(HttpClient().get(reverse('set_language')).status_code, 405)


class LanguageSwitchTests(TestCase):

    def switch(self, client, lang, next_url):
        return client.post(reverse('set_language'), {'language': lang, 'next': next_url})

    def test_switch_from_default_language(self):
        response = self.switch(HttpClient(), 'en', '/prona/')
        self.assertEqual(response['Location'], '/en/prona/')

    def test_switch_between_two_prefixed_languages(self):
        response = self.switch(HttpClient(), 'de', '/en/prona/')
        self.assertEqual(response['Location'], '/de/prona/')

    def test_switch_back_to_default_language_drops_prefix(self):
        response = self.switch(HttpClient(), 'sq', '/de/prona/')
        self.assertEqual(response['Location'], '/prona/')

    def test_every_language_pair_round_trips(self):
        codes = ['sq', 'en', 'it', 'el', 'fr', 'de']
        for source in codes:
            start = '/prona/' if source == 'sq' else f'/{source}/prona/'
            for target in codes:
                expected = '/prona/' if target == 'sq' else f'/{target}/prona/'
                with self.subTest(source=source, target=target):
                    response = self.switch(HttpClient(), target, start)
                    self.assertEqual(response['Location'], expected)

    def test_query_string_is_preserved(self):
        response = self.switch(HttpClient(), 'fr', '/prona/?transaction=rent&city=Tiran')
        self.assertEqual(response['Location'], '/fr/prona/?transaction=rent&city=Tiran')

    def test_cookie_is_set(self):
        response = self.switch(HttpClient(), 'it', '/prona/')
        self.assertEqual(response.cookies['django_language'].value, 'it')

    def test_unknown_language_falls_back_to_default(self):
        response = self.switch(HttpClient(), 'zz', '/en/prona/')
        self.assertEqual(response['Location'], '/prona/')

    def test_external_next_is_rejected(self):
        response = self.switch(HttpClient(), 'en', 'https://evil.example.com/steal')
        self.assertEqual(response['Location'], '/en/')

    def test_root_path_switches(self):
        self.assertEqual(self.switch(HttpClient(), 'el', '/')['Location'], '/el/')
        self.assertEqual(self.switch(HttpClient(), 'sq', '/el/')['Location'], '/')

    def test_falls_back_to_referer_when_next_missing(self):
        client = HttpClient()
        response = client.post(
            reverse('set_language'), {'language': 'de'}, HTTP_REFERER='/en/prona/',
        )
        self.assertEqual(response['Location'], '/de/prona/')


class LanguageRenderingTests(TestCase):

    def test_full_browser_flow_switches_every_time(self):
        client = HttpClient()

        response = client.post(
            reverse('set_language'), {'language': 'en', 'next': '/prona/'}, follow=True,
        )
        self.assertEqual(response.redirect_chain[-1][0], '/en/prona/')
        self.assertIn('Properties', page_title(response))

        response = client.post(
            reverse('set_language'), {'language': 'de', 'next': '/en/prona/'}, follow=True,
        )
        self.assertEqual(response.redirect_chain[-1][0], '/de/prona/')
        self.assertIn('Immobilien', page_title(response))

        response = client.post(
            reverse('set_language'), {'language': 'sq', 'next': '/de/prona/'}, follow=True,
        )
        self.assertEqual(response.redirect_chain[-1][0], '/prona/')
        self.assertIn('Pronat', page_title(response))

    def test_navbar_posts_to_the_working_endpoint(self):
        response = HttpClient().get('/en/prona/')
        html = response.content.decode()
        self.assertIn('action="/i18n/setlang/"', html)
        self.assertIn('name="next" value="/en/prona/"', html)

    def tearDown(self):
        translation.activate('sq')
