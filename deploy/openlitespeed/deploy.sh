#!/usr/bin/env bash
# Update openlovepdf.com on the OpenLiteSpeed VPS.
# Usage (root): bash /usr/local/lsws/openlovepdf.com/app/deploy/openlitespeed/deploy.sh
set -euo pipefail

V=/usr/local/lsws/openlovepdf.com
A=$V/app
P=$V/venv/bin/python
export DJANGO_SETTINGS_MODULE=openlovepdf.production

cd "$A"
echo "==> Pulling latest code (keeps .env, db.sqlite3 and uploaded media)"
git fetch --quiet origin
git reset --hard origin/main

echo "==> Dependencies"
$V/venv/bin/pip install -q -r requirements.txt

echo "==> Migrate / static / plans"
$P manage.py migrate --noinput
$P manage.py collectstatic --noinput
$P manage.py seed_plans || true
$P manage.py sync_site || true

chown -R nobody:nogroup "$V"

echo "==> Restarting app (lswsgi) and Celery"
pkill -f "[l]swsgi.*openlovepdf.com" || true
/usr/local/lsws/bin/lswsctrl restart
systemctl restart openlovepdf-celery openlovepdf-celerybeat || true

sleep 3
curl -fsS https://openlovepdf.com/healthz/ && echo && echo "Deployed."
