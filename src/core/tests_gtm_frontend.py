"""Крок 2 (Frontend): GTM у <head>, Consent Mode v2, cookie-банер, події dataLayer, атрибуція."""

import re
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

ROOT = Path(settings.BASE_DIR)
JS = ROOT / 'src' / 'core' / 'static' / 'js'
CSS = ROOT / 'src' / 'core' / 'static' / 'css'
TEMPLATES = ROOT / 'templates'

CHANGED_TEMPLATES = [
    TEMPLATES / 'base.html',
    TEMPLATES / 'partials' / 'cookie_banner.html',
    TEMPLATES / 'leads' / 'partials' / 'form.html',
]
CHANGED_JS = [
    JS / 'consent-default.js',
    JS / 'gtm-loader.js',
    JS / 'attribution.js',
    JS / 'analytics-events.js',
    JS / 'cookie-banner.js',
    JS / 'lead-form.js',
]
CHANGED_CSS = [CSS / 'cookie-banner.css']

TRACKING_FIELDS = (
    'lead_id', 'client_id', 'consent_marketing', 'consent_analytics',
    'gclid', 'gbraid', 'wbraid',
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
)

SCRIPT_RE = re.compile(r'<script\b([^>]*)>(.*?)</script>', re.S | re.I)
BANNER_RE = re.compile(r'<aside[^>]*data-cookie-banner[^>]*>', re.S)


class UkrainianByDefaultMixin:
    """Інші тести/сиди можуть лишити активною en у потоці — фіксуємо uk явно."""

    def setUp(self):
        super().setUp()
        translation.activate('uk')
        self.addCleanup(translation.deactivate)


def _head(html: str) -> str:
    return html.split('<head>', 1)[1].split('</head>', 1)[0]


class GtmHeadTests(UkrainianByDefaultMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_content')
        call_command('seed_en')

    def _pages(self):
        return {
            'uk': self.client.get(reverse('pages:home')),
            'en': self.client.get('/en/'),
        }

    def test_html_has_gtm_id_on_uk_and_en(self):
        for lang, response in self._pages().items():
            with self.subTest(lang=lang):
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertRegex(html, rf'<html lang="{lang}" data-gtm-id="GTM-TKSBZSZF">')

    def test_consent_default_first_and_sync_then_gtm_loader(self):
        for lang, response in self._pages().items():
            with self.subTest(lang=lang):
                head = _head(response.content.decode())
                after_charset = head.split('<meta charset="utf-8">', 1)[1].lstrip()
                tags = re.findall(r'<[^>]+>', after_charset)
                self.assertRegex(tags[0], r'^<script src="[^"]*js/consent-default\.js"></script>$|^<script src="[^"]*js/consent-default\.js">$')
                self.assertNotIn('async', tags[0])
                self.assertNotIn('defer', tags[0])
                self.assertIn('js/gtm-loader.js', tags[2])
                consent_pos = head.index('consent-default.js')
                self.assertLess(consent_pos, head.index('gtm-loader.js'))
                self.assertLess(consent_pos, head.index('rel="stylesheet"'))
                self.assertLess(head.index('gtm-loader.js'), head.index('rel="stylesheet"'))

    def test_no_noscript_gtm_no_direct_gtag_no_inline_scripts(self):
        for lang, response in self._pages().items():
            with self.subTest(lang=lang):
                html = response.content.decode()
                self.assertNotRegex(html, r'<noscript>[^<]*<iframe[^>]*googletagmanager')
                self.assertNotIn('gtag/js', html)
                self.assertNotRegex(html, r'["\']AW-\d+')
                for attrs, body in SCRIPT_RE.findall(html):
                    if 'application/ld+json' in attrs:
                        continue
                    self.assertIn('src=', attrs, f'inline <script> знайдено: {attrs!r}')
                    self.assertEqual(body.strip(), '')
                self.assertNotIn('onclick=', html)

    def test_body_scripts_order(self):
        html = self.client.get(reverse('pages:home')).content.decode()
        order = ['attribution.js', 'lead-form.js', 'main.js', 'cookie-banner.js', 'analytics-events.js']
        positions = [html.index(f'js/{name}') for name in order]
        self.assertEqual(positions, sorted(positions))


class CookieBannerTests(UkrainianByDefaultMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_content')
        call_command('seed_en')

    def _banner(self, html):
        return html.split('data-cookie-banner', 1)[1].split('</aside>', 1)[0]

    def test_banner_uk(self):
        html = self.client.get(reverse('pages:home')).content.decode()
        banner = self._banner(html)
        for text in ('Прийняти всі', 'Відхилити', 'Налаштувати', 'Зберегти вибір', 'Детальніше',
                     'Google Analytics 4', 'Google Ads', 'Enhanced Conversions'):
            self.assertIn(text, banner)
        for action in ('cookie-accept-all', 'cookie-reject', 'cookie-customize', 'cookie-save'):
            self.assertIn(f'data-action="{action}"', banner)
        self.assertRegex(banner, r'id="cookie-pref-necessary"[^>]*checked disabled')
        self.assertRegex(banner, r'data-consent-toggle="analytics"')
        self.assertRegex(banner, r'data-consent-toggle="marketing"')
        self.assertNotRegex(banner, r'data-consent-toggle="(analytics|marketing)"[^>]*checked')
        self.assertEqual(banner.count('type="checkbox"'), 3)
        self.assertIn('data-action="reset-cookies"', html.split('site-footer', 1)[1])

    def test_banner_en(self):
        html = self.client.get('/en/').content.decode()
        banner = self._banner(html)
        for text in ('Accept all', 'Reject', 'Customize', 'Save preferences', 'Learn more',
                     'Necessary', 'Analytics (Google Analytics 4)', 'Marketing (Google Ads)'):
            self.assertIn(text, banner)
        self.assertNotIn('Прийняти всі', banner)

    def test_single_privacy_link_in_banner_text(self):
        for url in (reverse('pages:home'), '/en/'):
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                text = html.split('id="cookie-banner-text"', 1)[1].split('</p>', 1)[0]
                self.assertEqual(text.count('<a '), 1)
                self.assertIn('cookie-banner__more', text)
                self.assertNotIn('Деталі — у', text)
                self.assertNotIn('Details are in the', text)

    def test_banner_buttons_equal_weight(self):
        html = self.client.get(reverse('pages:home')).content.decode()
        classes = re.findall(
            r'<button[^>]*class="([^"]+)"[^>]*data-action="cookie-(?:accept-all|reject|customize)"',
            html,
        )
        self.assertEqual(len(classes), 3)
        self.assertEqual(len(set(classes)), 1)

    def test_legacy_cookie_shows_banner_v2_hides(self):
        self.client.cookies['vartis_cookie_consent'] = '1'
        html = self.client.get(reverse('pages:home')).content.decode()
        self.assertNotRegex(BANNER_RE.search(html).group(0), r'\bhidden\b')
        self.client.cookies['vartis_cookie_consent'] = 'v2.a1.m0'
        html = self.client.get(reverse('pages:home')).content.decode()
        self.assertRegex(BANNER_RE.search(html).group(0), r'\bhidden\b')


class LeadFormHiddenFieldsTests(UkrainianByDefaultMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_content')

    def test_footer_form_has_tracking_fields_once(self):
        html = self.client.get(reverse('pages:home')).content.decode()
        form = html.split('id="lead-form-footer"', 1)[1].split('</form>', 1)[0]
        for name in TRACKING_FIELDS + ('form_id',):
            with self.subTest(name=name):
                self.assertEqual(
                    len(re.findall(rf'<input type="hidden" name="{name}"', form)), 1,
                )

    def test_modal_form_has_tracking_fields(self):
        html = self.client.get(reverse('pages:home')).content.decode()
        form = html.split('id="lead-form-modal"', 1)[1].split('</form>', 1)[0]
        for name in TRACKING_FIELDS:
            self.assertIn(f'name="{name}"', form)


class StaticHygieneTests(TestCase):
    def _read(self, path):
        return path.read_text(encoding='utf-8')

    def test_no_important_onclick_inline_style(self):
        for path in CHANGED_TEMPLATES + CHANGED_JS + CHANGED_CSS:
            with self.subTest(path=path.name):
                text = self._read(path)
                self.assertNotIn('!important', text)
                self.assertNotRegex(text, r'\bonclick\s*=')
        for path in CHANGED_TEMPLATES:
            with self.subTest(path=path.name):
                text = self._read(path)
                self.assertNotRegex(text, r'\son[a-z]+\s*=\s*["\']')
                styles = re.findall(r'\sstyle\s*=', text)
                # Єдиний дозволений: наявний style з CSS-змінними на <main> у base.html (до Кроку 2).
                allowed = 1 if path.name == 'base.html' else 0
                self.assertEqual(len(styles), allowed)
                for attrs, body in SCRIPT_RE.findall(text):
                    if 'application/ld+json' in attrs:
                        continue
                    self.assertEqual(body.strip(), '')

    def test_consent_default_contract(self):
        text = self._read(JS / 'consent-default.js')
        self.assertIn("'consent', 'default'", text)
        self.assertIn('wait_for_update: 500', text)
        self.assertIn("'ads_data_redaction', true", text)
        for key in ('ad_storage', 'ad_user_data', 'ad_personalization', 'analytics_storage'):
            self.assertIn(f"{key}: 'denied'", text)
        self.assertIn(r'^v2\.a([01])\.m([01])$', text)

    def test_gtm_loader_contract(self):
        text = self._read(JS / 'gtm-loader.js')
        self.assertIn('if (window.__vartisGtmLoaded) return;', text)
        self.assertIn('window.__vartisGtmLoaded = true;', text)
        self.assertIn("'gtm.start': Date.now()", text)
        self.assertIn('encodeURIComponent(gtmId)', text)

    def test_cookie_banner_js_does_not_load_or_reset_gtm(self):
        text = self._read(JS / 'cookie-banner.js')
        self.assertNotIn('googletagmanager.com/gtm.js', text)
        self.assertNotIn('__vartisGtmLoaded = false', text)
        self.assertIn("'cookie_consent_update'", text)
        self.assertIn('vartisConsentChanged', text)
        self.assertIn('Max-Age=', text)
        self.assertIn('SameSite=Lax', text)

    def test_generate_lead_only_from_hx_trigger(self):
        text = self._read(JS / 'analytics-events.js')
        self.assertIn("'vartisLeadSubmitted'", text)
        self.assertNotIn('htmx:afterRequest', text)
        self.assertNotIn('successful', text)
        self.assertIn("event: 'generate_lead'", text)
        self.assertNotRegex(text, r'\bmessage\s*:')
        self.assertNotRegex(text, r'\bname\s*:')
        self.assertNotIn('honeypot', text)
        for event in ('click_phone', 'click_messenger', 'click_email'):
            self.assertIn(event, text)

    def test_pii_not_persisted_in_storage(self):
        text = self._read(JS / 'lead-form.js')
        self.assertNotRegex(text, r'(localStorage|sessionStorage)\.setItem')
