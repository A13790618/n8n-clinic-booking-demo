#!/usr/bin/env bash
# Starts the demo. Everything listens on 127.0.0.1 only.
set -euo pipefail; cd "$(dirname "$0")"
[ -f .env ] || (umask 077; echo "DB_PASSWORD=$(openssl rand -hex 16)" > .env)  # random local password, never committed
. ./.env
docker start clinic-demo-db >/dev/null 2>&1 || docker run -d --name clinic-demo-db --network host -e MARIADB_ROOT_PASSWORD="$DB_PASSWORD" -e MARIADB_DATABASE=clinic -e MARIADB_USER=clinic -e MARIADB_PASSWORD="$DB_PASSWORD" -v clinic-demo-db:/var/lib/mysql mariadb:11 --port=3307 --bind-address=127.0.0.1 >/dev/null
db(){ docker exec -i -e MYSQL_PWD="$DB_PASSWORD" clinic-demo-db mariadb -h127.0.0.1 -P3307 -uclinic clinic; }
for i in $(seq 40); do echo 'select 1' | db >/dev/null 2>&1 && break; sleep 1; done
db < db/schema.sql; db < db/slots.sql
if ! docker start clinic-demo-n8n >/dev/null 2>&1; then
  N8N=(--network host -v clinic-demo-n8n:/home/node/.n8n -e N8N_LISTEN_ADDRESS=127.0.0.1 -e N8N_DIAGNOSTICS_ENABLED=false -e N8N_PERSONALIZATION_ENABLED=false -e N8N_SECURE_COOKIE=false)
  docker run -d --name clinic-demo-n8n "${N8N[@]}" n8nio/n8n:latest >/dev/null
  # First start creates the encryption key, so import only after n8n is up.
  for i in $(seq 90); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5678/healthz/readiness)" = 200 ] && break; sleep 1; done
  printf '[{"id":"clinicdb00000001","name":"Clinic demo DB","type":"mySql","data":{"host":"127.0.0.1","port":3307,"database":"clinic","user":"clinic","password":"%s"}}]' "$DB_PASSWORD" |
    docker exec -i clinic-demo-n8n sh -c 'umask 077; cat > /tmp/c.json; n8n import:credentials --input=/tmp/c.json; rm /tmp/c.json'
  docker exec -i clinic-demo-n8n sh -c 'cat > /tmp/w.json; n8n import:workflow --input=/tmp/w.json; n8n publish:workflow --id=clinicBooking001' < workflow.json
  docker restart clinic-demo-n8n >/dev/null
fi
for i in $(seq 30); do [ "$(curl -s -o /dev/null -w '%{http_code}' -m 3 http://127.0.0.1:5678/webhook/clinic-board)" = 200 ] && break; sleep 1; done
echo "n8n ready: $(curl -s -o /dev/null -w '%{http_code}' -m 5 http://127.0.0.1:5678/webhook/clinic-board)"
