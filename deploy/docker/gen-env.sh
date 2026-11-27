#!/usr/bin/env bash
# .env для Droplet з .env.docker.example. Секрети не друкує і не перезаписує .env.
# Usage: bash deploy/docker/gen-env.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

SRC="$ROOT/.env.docker.example"
DST="$ROOT/.env"

if ! command -v python3 >/dev/null 2>&1; then
  echo "FATAL: python3 is required"
  exit 1
fi
if [ ! -f "$SRC" ]; then
  echo "FATAL: missing .env.docker.example"
  exit 1
fi
if [ -f "$DST" ]; then
  echo "FATAL: .env already exists — refuse to overwrite"
  exit 1
fi

export VARTIS_GEN_SECRET
export VARTIS_GEN_DB_PASSWORD
VARTIS_GEN_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')"
VARTIS_GEN_DB_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"

python3 - <<'PY'
import os
from pathlib import Path

secret = os.environ["VARTIS_GEN_SECRET"]
password = os.environ["VARTIS_GEN_DB_PASSWORD"]
lines = Path(".env.docker.example").read_text(encoding="utf-8").splitlines(keepends=True)
out = []
seen_secret = False
seen_db = False
for line in lines:
    if line.startswith("SECRET_KEY="):
        out.append(f"SECRET_KEY={secret}\n")
        seen_secret = True
    elif line.startswith("POSTGRES_PASSWORD="):
        out.append(f"POSTGRES_PASSWORD={password}\n")
        seen_db = True
    else:
        out.append(line if line.endswith("\n") else line + "\n")
if not seen_secret or not seen_db:
    raise SystemExit("FATAL: template is missing SECRET_KEY or POSTGRES_PASSWORD")
Path(".env").write_text("".join(out), encoding="utf-8")
PY

unset VARTIS_GEN_SECRET VARTIS_GEN_DB_PASSWORD
chmod 600 "$DST"

python3 - <<'PY'
from pathlib import Path

vals = {}
for line in Path(".env").read_text(encoding="utf-8").splitlines():
    if not line or line.startswith("#") or "=" not in line:
        continue
    key, value = line.split("=", 1)
    vals[key] = value
missing = [key for key in ("SECRET_KEY", "POSTGRES_PASSWORD") if not vals.get(key)]
if missing:
    raise SystemExit("FATAL: empty " + ",".join(missing))
PY

echo "==> wrote .env (SECRET_KEY + POSTGRES_PASSWORD generated, chmod 600)"
echo "==> verify:"
grep -E '^(DJANGO_SETTINGS_MODULE|ALLOWED_HOSTS|CSRF_TRUSTED_ORIGINS|SESSION_COOKIE_SECURE|CSRF_COOKIE_SECURE|SECURE_SSL_REDIRECT|PUBLIC_SITE_URL|POSTGRES_DB|POSTGRES_USER)=' "$DST"
if grep -E '^(ALLOWED_HOSTS|CSRF_TRUSTED_ORIGINS)=.*DROPLET_IP' "$DST"; then
  echo "FATAL: DROPLET_IP token in ALLOWED_HOSTS/CSRF_TRUSTED_ORIGINS"
  exit 1
fi
if ! grep -q '^ALLOWED_HOSTS=161\.35\.21\.107,127\.0\.0\.1,localhost,web$' "$DST"; then
  echo "FATAL: ALLOWED_HOSTS must include the droplet IP"
  exit 1
fi
if ! grep -q '^CSRF_TRUSTED_ORIGINS=http://161\.35\.21\.107$' "$DST"; then
  echo "FATAL: CSRF_TRUSTED_ORIGINS must be the HTTP IP origin"
  exit 1
fi
if ! grep -q '^SESSION_COOKIE_SECURE=False$' "$DST"; then
  echo "FATAL: SESSION_COOKIE_SECURE must be False on HTTP"
  exit 1
fi
if ! grep -q '^CSRF_COOKIE_SECURE=False$' "$DST"; then
  echo "FATAL: CSRF_COOKIE_SECURE must be False on HTTP"
  exit 1
fi
if ! grep -q '^SECURE_SSL_REDIRECT=False$' "$DST"; then
  echo "FATAL: SECURE_SSL_REDIRECT must stay False (TLS is nginx)"
  exit 1
fi
if ! grep -q '^DJANGO_SETTINGS_MODULE=config\.settings\.production$' "$DST"; then
  echo "FATAL: DJANGO_SETTINGS_MODULE must be production"
  exit 1
fi
