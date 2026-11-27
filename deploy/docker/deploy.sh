#!/usr/bin/env bash
# HTTP-first деплой на Droplet. SSL overlay вмикається сам, якщо сертифікат уже є.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.prod.yml)
SERVICES=(db web nginx)

if ls /etc/letsencrypt/live/*/fullchain.pem >/dev/null 2>&1; then
  COMPOSE+=(-f docker-compose.ssl.yml)
  echo "==> SSL overlay enabled"
fi

free_host_ports() {
  if command -v systemctl >/dev/null 2>&1; then
    systemctl stop nginx 2>/dev/null || true
    systemctl disable nginx 2>/dev/null || true
    systemctl stop gunicorn 2>/dev/null || true
  fi
  if command -v fuser >/dev/null 2>&1; then
    fuser -k 80/tcp >/dev/null 2>&1 || true
    fuser -k 443/tcp >/dev/null 2>&1 || true
  fi
}

web_healthz_ok() {
  "${COMPOSE[@]}" exec -T web python -c \
    "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz/', timeout=5)" \
    >/dev/null 2>&1
}

backup_db_if_alive() {
  local cid running stamp outfile
  cid="$("${COMPOSE[@]}" ps -q db 2>/dev/null || true)"
  if [ -z "$cid" ]; then
    echo "==> db container absent — skip pg_dump"
    return 0
  fi
  running="$(docker inspect -f '{{.State.Running}}' "$cid" 2>/dev/null || echo false)"
  if [ "$running" != "true" ]; then
    echo "==> db container is not running — skip pg_dump"
    return 0
  fi
  mkdir -p "$ROOT/backups"
  stamp="$(date +%Y%m%d-%H%M%S)"
  outfile="$ROOT/backups/vartis-${stamp}.sql"
  echo "==> pg_dump → backups/vartis-${stamp}.sql"
  "${COMPOSE[@]}" exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' >"$outfile"
  if [ ! -s "$outfile" ]; then
    echo "FATAL: pg_dump is empty"
    exit 1
  fi
}

free_host_ports

echo "==> stop nginx (вільні 80/443 на час рестарту web)"
"${COMPOSE[@]}" stop nginx 2>/dev/null || true

backup_db_if_alive

echo "==> up -d --build db web"
"${COMPOSE[@]}" up -d --build db web

echo "==> wait web /healthz/ (до 120 с)"
ok=0
deadline=$((SECONDS + 120))
while [ "$SECONDS" -lt "$deadline" ]; do
  if web_healthz_ok; then
    ok=1
    break
  fi
  sleep 3
done

if [ "$ok" -ne 1 ]; then
  echo "WARN: web /healthz/ not ready — logs:"
  "${COMPOSE[@]}" logs --tail=40 web db
  exit 1
fi

echo "==> up -d nginx"
"${COMPOSE[@]}" up -d nginx

echo "==> inventory"
missing=0
for svc in "${SERVICES[@]}"; do
  # Compose v2: "running"; Compose v5: "Up".
  if "${COMPOSE[@]}" ps "$svc" 2>/dev/null | grep -Eiq 'running|up '; then
    echo "OK: $svc"
  else
    echo "MISSING: $svc (перевір compose ps + curl /healthz/)"
    missing=1
  fi
done

echo "==> curl http://127.0.0.1/healthz/"
host_ok=0
for _ in $(seq 1 20); do
  if body="$(curl -fsS http://127.0.0.1/healthz/ 2>/dev/null)" && [ "$body" = "ok" ]; then
    host_ok=1
    break
  fi
  sleep 1
done

if [ "$host_ok" -ne 1 ]; then
  echo "FATAL: curl http://127.0.0.1/healthz/ failed"
  missing=1
fi

if [ "$missing" -ne 0 ]; then
  "${COMPOSE[@]}" ps
  exit 1
fi

echo "==> http://127.0.0.1/healthz/ ok"
