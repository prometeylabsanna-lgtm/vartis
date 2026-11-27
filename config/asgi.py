import os

from django.core.asgi import get_asgi_application

# Той самий прод-дефолт, що й wsgi.py. manage.py для локальної роботи — develop.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

application = get_asgi_application()
