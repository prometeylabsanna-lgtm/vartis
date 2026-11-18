from datetime import date

from django.test import TestCase

from src.blog.models import Article
from src.cases.models import CaseStudy
from src.core.seo_copy import SERVICE_SEO
from src.core.slug_renames import ARTICLE_SLUGS, CASE_SLUGS, SERVICE_SLUGS
from src.pages.models import ServicePage

CRIM = 'kryminalni-provadzhennia'


class OldSlugRedirectTests(TestCase):
    def _assert_single_301(self, old_url, new_url):
        response = self.client.get(old_url)
        self.assertEqual(response.status_code, 301, old_url)
        self.assertEqual(response['Location'], new_url, old_url)

    def test_every_old_slug_is_one_hop_301(self):
        groups = (
            ('/blog/', ARTICLE_SLUGS),
            ('/keisy/', CASE_SLUGS),
            ('/posluhy/', SERVICE_SLUGS),
        )
        for prefix, mapping in groups:
            for old, new in mapping.items():
                self._assert_single_301(f'{prefix}{old}/', f'{prefix}{new}/')
                # без кінцевого слеша — теж один стрибок, без ланцюжка через APPEND_SLASH
                self._assert_single_301(f'{prefix}{old}', f'{prefix}{new}/')

    def test_query_string_is_kept(self):
        self._assert_single_301(
            '/keisy/kryminalne-provadzhennya/?utm_source=x&a=1',
            '/keisy/kryminalne-provadzhennia/?utm_source=x&a=1',
        )

    def test_target_is_live_page_not_redirect(self):
        CaseStudy.objects.get_or_create(
            slug='kryminalne-provadzhennia',
            defaults={'title': 'Кейс', 'category': 'К', 'excerpt': 'Опис', 'is_published': True},
        )
        CaseStudy.objects.filter(slug='kryminalne-provadzhennia').update(is_published=True)
        response = self.client.get('/keisy/kryminalne-provadzhennya/', follow=True)
        self.assertEqual(response.redirect_chain, [('/keisy/kryminalne-provadzhennia/', 301)])
        self.assertEqual(response.status_code, 200)

    def test_new_slugs_are_not_redirected(self):
        response = self.client.get('/keisy/kryminalne-provadzhennia/')
        self.assertNotEqual(response.status_code, 301)


class SitemapLastmodTests(TestCase):
    def test_cases_have_lastmod_and_articles_use_publish_date(self):
        case = CaseStudy.objects.create(slug='case-x', title='Кейс', category='К', excerpt='Опис')
        Article.objects.create(
            slug='art-x', title='Т', category='К', published_at=date(2025, 1, 5), excerpt='Е',
        )
        body = self.client.get('/sitemap.xml').content.decode()
        self.assertIn('/keisy/case-x/', body)
        self.assertIn(f'<lastmod>{case.updated_at.date().isoformat()}', body)
        self.assertIn('<lastmod>2025-01-05</lastmod>', body)


class KryminalniDescriptionTests(TestCase):
    def test_description_length_140_160(self):
        desc = SERVICE_SEO[CRIM]['description']
        self.assertGreaterEqual(len(desc), 140)
        self.assertLessEqual(len(desc), 160)

    def test_rendered_meta_description(self):
        ServicePage.objects.create(slug=CRIM, title='Інформаційна підтримка у кримінальних провадженнях')
        response = self.client.get(f'/posluhy/{CRIM}/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'<meta name="description" content="{SERVICE_SEO[CRIM]["description"]}">')

    def test_data_migration_updates_only_old_seed_text(self):
        import importlib

        from django.apps import apps as django_apps

        mig = importlib.import_module('src.pages.migrations.0009_kryminalni_seo_description')
        page = ServicePage.objects.create(slug=CRIM, title='T', seo_description=mig.OLD_DESCRIPTIONS[1])
        mig.set_description(django_apps, None)
        page.refresh_from_db()
        self.assertEqual(page.seo_description, mig.NEW_DESCRIPTION)
        self.assertEqual(mig.NEW_DESCRIPTION, SERVICE_SEO[CRIM]['description'])

        page.seo_description = 'Ручна правка з CMS'
        page.save()
        mig.set_description(django_apps, None)
        page.refresh_from_db()
        self.assertEqual(page.seo_description, 'Ручна правка з CMS')


class ServiceSitemapLastmodTests(TestCase):
    def _service_urls(self, body):
        import re

        return {
            loc: re.findall(r'<lastmod>([^<]+)</lastmod>', rest)
            for loc, rest in re.findall(r'<loc>([^<]+)</loc>(.*?)</url>', body, re.S)
            if '/posluhy/' in loc
        }

    def test_saved_service_has_lastmod(self):
        page = ServicePage.objects.create(slug='konsaltynh', title='Консалтинг')
        self.assertIsNotNone(page.updated_at)
        body = self.client.get('/sitemap.xml').content.decode()
        urls = self._service_urls(body)
        self.assertEqual(urls['http://testserver/posluhy/konsaltynh/'], [page.updated_at.date().isoformat()])

    def test_legacy_service_without_date_has_no_lastmod(self):
        page = ServicePage.objects.create(slug='konsaltynh', title='Консалтинг')
        ServicePage.objects.filter(pk=page.pk).update(updated_at=None)  # як після міграції 0010
        body = self.client.get('/sitemap.xml').content.decode()
        urls = self._service_urls(body)
        self.assertEqual(urls['http://testserver/posluhy/konsaltynh/'], [])
        self.assertNotIn('<lastmod></lastmod>', body)
        self.assertNotIn('None', body)

    def test_editorial_sync_does_not_touch_service_updated_at(self):
        from datetime import datetime, timezone

        from src.core.content_sync import _normalize_queryset

        fixed = datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)
        page = ServicePage.objects.create(slug='konsaltynh', title="Пов'язані ризики")
        ServicePage.objects.filter(pk=page.pk).update(updated_at=fixed)
        _normalize_queryset(ServicePage)
        page.refresh_from_db()
        self.assertEqual(page.title, 'Повʼязані ризики')
        self.assertEqual(page.updated_at, fixed)
