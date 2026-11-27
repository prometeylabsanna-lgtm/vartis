# Деплой Vartis на DigitalOcean Droplet

Стек: Docker Compose, nginx, gunicorn, PostgreSQL. Спочатку сайт по HTTP на
`161.35.21.107`, сертифікат — окремим кроком, коли зʼявиться домен.

Каталог на сервері: `/var/www/vartis`.

`manage.py` без змінної середовища бере `config.settings.develop` (локальна робота).
`config/wsgi.py` і `config/asgi.py` за замовчуванням беруть `config.settings.production`.
У контейнері модуль ще раз заданий у `docker-compose.yml` і в `.env`.

Контейнер `web` працює від root: так named volume `media` і `staticfiles` точно записувані.

## 1. HTTP по IP

На Droplet:

```bash
cd /var/www/vartis
bash deploy/docker/install-docker.sh
bash deploy/docker/gen-env.sh
bash deploy/docker/deploy.sh
curl -fsS http://127.0.0.1/healthz/
curl -sI -H "Host: 161.35.21.107" http://127.0.0.1/ | head
```

`gen-env.sh` створює `.env` один раз (chmod 600) і не друкує секрети. Якщо `.env`
вже є, скрипт зупиняється. Після правки `.env` перестворіть web:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --force-recreate web
bash deploy/docker/deploy.sh
```

`deploy.sh` звільняє порти 80/443, зупиняє хостовий nginx, знімає `pg_dump` у
`backups/`, якщо контейнер `db` уже живий, піднімає `db` і `web`, чекає
`/healthz/` до 120 с, потім nginx.

На HTTP у `.env` мають бути `SESSION_COOKIE_SECURE=False`,
`CSRF_COOKIE_SECURE=False`, `SECURE_SSL_REDIRECT=False`.

## 2. Дані

SQLite з ноутбука в контейнер не монтується. Дамп і media не комітити.

```bash
# Mac
./deploy/docker/sync-data.sh export
./deploy/docker/sync-data.sh push vartis:/var/www/vartis --yes
```

Імпорт робить `flush`, тож суперюзера створюють після нього:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec web \
  python manage.py createsuperuser
```

## 3. SSL

Коли DNS A вказує на IP:

1. Замінити `DOMAIN` у `deploy/nginx/docker.prod.conf` на домен.
2. Зупинити nginx і випустити сертифікат на хості:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml stop nginx
certbot certonly --standalone -d DOMAIN -d www.DOMAIN --agree-tos -m admin@DOMAIN
```

3. Оновити `.env`: домен в `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS=https://домен`,
   `PUBLIC_SITE_URL=https://домен`, обидва cookie `SECURE=True`.
   `SECURE_SSL_REDIRECT` лишити `False`. HSTS у Django не вмикати на цьому кроці.
4. `bash deploy/docker/deploy.sh` сам додасть `docker-compose.ssl.yml`, якщо є
   `/etc/letsencrypt/live/*/fullchain.pem`.
