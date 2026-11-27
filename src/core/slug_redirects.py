"""301 зі старих транслітів (ya/yi/yu) на нові слаги (ia/ii/iu).

Джерело мапи — src/core/slug_renames.py (та сама, що перейменовує записи в БД).
Один стрибок: старий URL (зі слешем або без) одразу веде на канонічний новий,
query string зберігається.
"""

from __future__ import annotations

import re

from django.urls import re_path, reverse
from django.views.generic import RedirectView

from src.core.slug_renames import ARTICLE_SLUGS, SERVICE_SLUGS


class SlugRedirectView(RedirectView):
    permanent = True
    url_name = ''
    new_slug = ''

    def get_redirect_url(self, *args, **kwargs):
        url = reverse(self.url_name, kwargs={'slug': self.new_slug})
        query = self.request.META.get('QUERY_STRING', '')
        if query:
            url = f'{url}?{query}'
        return url


# Кейси з публічного сайту зняті — 301 лише для блогу і послуг.
_GROUPS = (
    ('blog/', 'blog:detail', ARTICLE_SLUGS),
    ('posluhy/', 'pages:service_detail', SERVICE_SLUGS),
)


def _patterns():
    patterns = []
    for prefix, url_name, mapping in _GROUPS:
        for old, new in mapping.items():
            if old == new:
                continue
            patterns.append(
                re_path(
                    rf'^{re.escape(prefix)}{re.escape(old)}/?$',
                    SlugRedirectView.as_view(url_name=url_name, new_slug=new),
                )
            )
    return patterns


urlpatterns = _patterns()
