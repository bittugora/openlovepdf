#!/usr/bin/env bash
# Register openlovepdf.com as its OWN OpenLiteSpeed virtual host (separate from
# the image's "Example" vhost) so other projects/domains can live on the same VPS.
# Idempotent. Usage (as root on the VPS): bash deploy/openlitespeed/setup_vhost.sh
set -euo pipefail

DOMAIN="openlovepdf.com"
VH_ROOT="/usr/local/lsws/${DOMAIN}"
HTTPD="/usr/local/lsws/conf/httpd_config.conf"
VHCONF_DIR="/usr/local/lsws/conf/vhosts/${DOMAIN}"
EXAMPLE_VHCONF="/usr/local/lsws/conf/vhosts/Example/vhconf.conf"
SRC_DIR="$(cd "$(dirname "$0")" && pwd)"

cp -a "$HTTPD" "${HTTPD}.bak.$(date +%s)"
cp -a "$EXAMPLE_VHCONF" "${EXAMPLE_VHCONF}.bak.$(date +%s)"

# 1. vhost config
mkdir -p "$VHCONF_DIR" "$VH_ROOT/html/.well-known/acme-challenge" "$VH_ROOT/logs" "$VH_ROOT/home"
install -m 750 -o lsadm -g nogroup "$SRC_DIR/vhconf.conf" "$VHCONF_DIR/vhconf.conf"
chown lsadm:nogroup "$VHCONF_DIR"

# 2. virtualhost block in httpd_config.conf
if ! grep -q "^virtualhost ${DOMAIN}" "$HTTPD"; then
  cat >> "$HTTPD" <<EOF

virtualhost ${DOMAIN} {
    vhRoot                   ${VH_ROOT}
    configFile               conf/vhosts/${DOMAIN}/vhconf.conf
    allowSymbolLink          1
    enableScript             1
    restrained               1
    setUIDMode               0
}
EOF
fi

# 3. listener mappings: domain -> its own vhost; Example stays the catch-all (*)
python3 - "$HTTPD" "$DOMAIN" <<'PY'
import re, sys
path, domain = sys.argv[1], sys.argv[2]
text = open(path).read()
names = {domain, "www." + domain}

def fix_listener(m):
    block = m.group(0)
    lines = []
    for line in block.splitlines():
        mm = re.match(r"(\s*map\s+)(\S+)\s+(.*)$", line)
        if mm:
            vh = mm.group(2)
            hosts = [h.strip() for h in mm.group(3).split(",") if h.strip()]
            if vh == domain:
                continue  # re-added below
            hosts = [h for h in hosts if h not in names]
            if not hosts:
                continue
            line = f"{mm.group(1)}{vh} {', '.join(hosts)}"
        lines.append(line)
    # insert our map before closing brace
    lines.insert(len(lines) - 1, f"    map                      {domain} {domain}, www.{domain}")
    return "\n".join(lines)

text = re.sub(r"^listener\s+\S+\s*\{.*?^\}", fix_listener, text, flags=re.S | re.M)
open(path, "w").write(text)
PY

# 4. Example vhost no longer serves this domain's certificate
python3 - "$EXAMPLE_VHCONF" "$DOMAIN" <<'PY'
import re, sys
path, domain = sys.argv[1], sys.argv[2]
text = open(path).read()
text = re.sub(r"\nvhssl\s*\{[^}]*live/" + re.escape(domain) + r"/[^}]*\}\s*", "\n", text)
open(path, "w").write(text)
PY

# 5. certbot renewals use this vhost's webroot
RENEW="/etc/letsencrypt/renewal/${DOMAIN}.conf"
if [ -f "$RENEW" ]; then
  sed -i "s|/usr/local/lsws/Example/html|${VH_ROOT}/html|g" "$RENEW"
  grep -q "^renew_hook\|^post_hook" "$RENEW" || \
    sed -i "/^\[renewalparams\]/a post_hook = /usr/local/lsws/bin/lswsctrl restart" "$RENEW"
fi

chown -R nobody:nogroup "$VH_ROOT"
/usr/local/lsws/bin/lswsctrl restart
echo "OpenLiteSpeed vhost for ${DOMAIN} configured."
