#!/bin/sh
set -eu

echo "==> Waiting for PostgreSQL (up to 60s)"
python - <<'PY'
import os
import sys
import time

import psycopg

url = os.environ.get("DATABASE_URL", "")
if not url:
    print("FATAL: DATABASE_URL is empty")
    sys.exit(1)
if url.startswith("postgres://"):
    url = "postgresql://" + url[len("postgres://"):]

deadline = time.monotonic() + 60
while time.monotonic() < deadline:
    try:
        with psycopg.connect(url, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        print("==> DB ready")
        break
    except psycopg.OperationalError:
        time.sleep(2)
else:
    print("FATAL: DB not ready")
    sys.exit(1)
PY

echo "==> migrate"
python manage.py migrate --noinput

echo "==> collectstatic"
python manage.py collectstatic --noinput

exec "$@"
