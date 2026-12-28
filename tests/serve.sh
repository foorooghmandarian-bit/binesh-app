#!/bin/bash
# Starts everything the tests need:
#   :8000  the real function (supabase/functions/api/index.ts) on a fake database, fake Claude, fake speech-to-text, two fake payment gateways
#   :8001  test hooks (flags, logs, reset)
#   :8465  a mail server that keeps what it gets, with a certificate made on the spot
#   :8080  the site, served from the repo root
# usage: tests/serve.sh bg|inline      (bg = with background jobs, as on Supabase)
cd "$(dirname "$0")"
pkill -f "deno run.*tests/entry.ts" 2>/dev/null; pkill -f "http.server 8080" 2>/dev/null; sleep 0.4
CERT=$(mktemp -d)/mail.crt
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost" -addext "basicConstraints=critical,CA:FALSE" -keyout "${CERT%crt}key" -out "$CERT" 2>/dev/null
TEST_CERT=$CERT MAIL_HOST=localhost MAIL_PORT=8465 MAIL_LOGIN="codes@azno.test abcd efgh ijkl mnop" \
BG=$([ "$1" = "inline" ] && echo 0 || echo 1) SUPABASE_URL=http://localhost:8000 SUPABASE_ANON_KEY=sb_publishable_test SUPABASE_SERVICE_ROLE_KEY=x \
  ANTHROPIC_API_KEY=test-anthropic ELEVENLABS_API_KEY=test-eleven ADMIN_KEY=test-admin SITE_URL=http://localhost:8080 \
  nohup deno run --allow-net --allow-env --allow-read --import-map=import_map.json "$PWD/entry.ts" > /tmp/binesh-api.log 2>&1 &
nohup python3 -m http.server 8080 --directory .. > /tmp/binesh-site.log 2>&1 &
for i in $(seq 1 40); do curl -s -o /dev/null localhost:8001 && curl -s -o /dev/null localhost:8080 && break; sleep 0.5; done
echo "ready (mode: ${1:-bg})"
