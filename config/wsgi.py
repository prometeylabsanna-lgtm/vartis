import os

from django.core.wsgi import get_wsgi_application

# Gunicorn на Droplet. Локальний manage.py лишає develop — див. manage.py.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

application = get_wsgi_application()
