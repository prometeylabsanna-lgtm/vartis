from datetime import timedelta
from pathlib import Path

from src.core.colors import UNFOLD_BASE, UNFOLD_PRIMARY

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DEBUG = False

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

INSTALLED_APPS = [
    'unfold',
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'django.contrib.admin',
    'django.contrib.auth',
    'src.core.axes_config.AxesUkConfig',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'django.forms',
    'modeltranslation',
    'django_htmx',
    'csp',
    'src.core',
    'src.pages',
    'src.blog',
    'src.cases',
    'src.leads',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'src.core.middleware_language.ForceAdminUkrainianMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'axes.middleware.AxesMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
    'csp.middleware.CSPMiddleware',
    'src.core.middleware_seo.SeoRobotsMiddleware',
    'src.core.middleware_language.PublicLanguageCookieMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'src.core.context_processors.site_settings',
                'src.core.cms_context.site_cms',
            ],
        },
    },
]

# Щоб admin/unfold віджети брали overrides з templates/ (URL, file input тощо).
FORM_RENDERER = 'django.forms.renderers.TemplatesSetting'

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Ліміт форми заявки. На кількох процесах лічильник спільний лише зі спільним cache.
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'vartis',
    }
}

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# 5 невдалих входів за 5 хвилин — окремо для IP і для імені.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=5)
AXES_LOCKOUT_PARAMETERS = ['ip_address', 'username']
AXES_RESET_ON_SUCCESS = True
AXES_ONLY_ADMIN_SITE = True
AXES_COOLOFF_MESSAGE = 'Забагато невдалих спроб входу. Спробуйте знову за 5 хвилин.'
AXES_LOCKOUT_TEMPLATE = 'security/lockout.html'
AXES_CLIENT_IP_CALLABLE = 'src.core.client_ip.client_ip'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'uk'
LANGUAGES = [
    ('uk', 'Українська'),
    ('en', 'English'),
]
# Українські переклади інтерфейсу Unfold (кнопки, дії, підказки) — locale/uk.
LOCALE_PATHS = [BASE_DIR / 'locale']
MODELTRANSLATION_DEFAULT_LANGUAGE = 'uk'
MODELTRANSLATION_LANGUAGES = ('uk', 'en')
MODELTRANSLATION_FALLBACK_LANGUAGES = {'default': ('uk',)}
MODELTRANSLATION_ENABLE_FALLBACKS = True
MODELTRANSLATION_AUTO_POPULATE = False


def _en_field_label(verbose_name, lang):
    if lang == 'en':
        return f'{verbose_name} (EN)'
    return str(verbose_name)


MODELTRANSLATION_BUILD_LOCALIZED_VERBOSE_NAME = _en_field_label
TIME_ZONE = 'Europe/Kyiv'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = []
STATICFILES_FINDERS = [
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
]
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

EMAIL_HOST = config('EMAIL_HOST', default='')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@vartis.ua')
LEAD_EMAIL_TO = config('LEAD_EMAIL_TO', default='')
TELEGRAM_BOT_TOKEN = config('TELEGRAM_BOT_TOKEN', default='')
TELEGRAM_CHAT_ID = config('TELEGRAM_CHAT_ID', default='')
CRM_WEBHOOK_URL = config('CRM_WEBHOOK_URL', default='')
GTM_ID = config('GTM_ID', default='GTM-TKSBZSZF')

# Канонічний origin без слеша в кінці, напр. https://vartis.ua
PUBLIC_SITE_URL = config('PUBLIC_SITE_URL', default='').rstrip('/')
# None = авто (noindex на vercel/localhost); True/False = примусово
_seo_index_raw = config('SEO_ALLOW_INDEXING', default='')
if _seo_index_raw == '':
    SEO_ALLOW_INDEXING = None
else:
    SEO_ALLOW_INDEXING = config('SEO_ALLOW_INDEXING', default=False, cast=bool)

CONTENT_SECURITY_POLICY = {
    # Unfold/Alpine на /admin/ потребує eval для x-show тощо — інакше #modal-overlay лишається видимим.
    'EXCLUDE_URL_PREFIXES': ('/admin/',),
    'DIRECTIVES': {
        'default-src': ["'self'"],
        'script-src': [
            "'self'",
            'https://www.googletagmanager.com',
            'https://cdn.jsdelivr.net',
            'https://tagassistant.google.com',
            'https://www.googleadservices.com',
            'https://googleads.g.doubleclick.net',
            'https://www.google-analytics.com',
            'https://ssl.google-analytics.com',
        ],
        'style-src': [
            "'self'",
            "'unsafe-inline'",
            'https://cdn.jsdelivr.net',
            'https://www.googletagmanager.com',
            'https://tagassistant.google.com',
            'https://fonts.googleapis.com',
        ],
        'font-src': [
            "'self'",
            'data:',
            'https://fonts.gstatic.com',
            'https://tagassistant.google.com',
        ],
        'img-src': ["'self'", 'data:', 'https:'],
        'frame-src': [
            "'self'",
            'https://www.google.com',
            'https://maps.google.com',
            'https://www.googletagmanager.com',
            'https://tagassistant.google.com',
            'https://bid.g.doubleclick.net',
            'https://td.doubleclick.net',
        ],
        'connect-src': [
            "'self'",
            'https://www.google-analytics.com',
            'https://www.googletagmanager.com',
            'https://tagassistant.google.com',
            'https://*.google-analytics.com',
            'https://analytics.google.com',
            'https://*.analytics.google.com',
            'https://www.google.com',
            'https://www.google.com.ua',
            'https://www.googleadservices.com',
            'https://ad.doubleclick.net',
            'https://stats.g.doubleclick.net',
            'https://pagead2.googlesyndication.com',
        ],
    },
}

def _vartis_unfold_navigation():
    from src.core.site_content_registry import build_content_sidebar_groups

    cms_groups = build_content_sidebar_groups()
    return [
        {
            'title': 'Налаштування',
            'separator': True,
            'items': [
                {
                    'title': 'Налаштування сайту',
                    'icon': 'settings',
                    'link': '/admin/core/sitesettings/1/change/',
                },
                {
                    'title': 'Вікно заявки',
                    'icon': 'chat',
                    'link': '/admin/leads/leadmodal/',
                },
                {
                    'title': 'Інтерфейс',
                    'icon': 'translate',
                    'link': '/admin/core/interfacecopy/',
                },
                {
                    'title': 'Недавні дії',
                    'icon': 'history',
                    'link': '/admin/recent-actions/',
                },
            ],
        },
        *cms_groups,
        {
            'title': 'Контент',
            'separator': True,
            'items': [
                {
                    'title': 'Статті блогу',
                    'icon': 'article',
                    'link': '/admin/blog/article/',
                },
                {
                    'title': 'Сторінка блогу',
                    'icon': 'feed',
                    'link': '/admin/blog/blogpage/',
                },
                {
                    'title': 'Банер у статті',
                    'icon': 'campaign',
                    'link': '/admin/blog/blogarticlebanner/',
                },
                {
                    'title': 'Заявки',
                    'icon': 'mail',
                    'link': '/admin/leads/lead/',
                },
            ],
        },
    ]


UNFOLD = {
    'SITE_TITLE': 'Vartis Intelligence',
    'SITE_HEADER': 'Vartis Intelligence',
    'SITE_URL': '/',
    'SITE_LOGO': {
        'light': '/static/images/logo-sm.webp',
        'dark': '/static/images/logo-sm.webp',
    },
    'SITE_FAVICONS': [
        {
            'rel': 'icon',
            'sizes': 'any',
            'href': '/static/images/favicon.ico',
        },
        {
            'rel': 'icon',
            'type': 'image/png',
            'sizes': '32x32',
            'href': '/static/images/favicon.png',
        },
        {
            'rel': 'apple-touch-icon',
            'sizes': '180x180',
            'href': '/static/images/apple-touch-icon.png',
        },
    ],
    'SHOW_HISTORY': True,
    'COLORS': {
        'primary': UNFOLD_PRIMARY,
        'base': UNFOLD_BASE,
    },
    'STYLES': [
        '/static/css/admin/vartis_unfold.css',
        '/static/css/admin/cms_tabs.css',
    ],
    'SCRIPTS': [
        '/static/js/admin/cms_image_preview.js',
        '/static/js/admin/cms_nested_tabs.js',
    ],
    'SIDEBAR': {
        'show_search': True,
        'show_all_applications': False,
        'navigation': _vartis_unfold_navigation(),
    },
}
