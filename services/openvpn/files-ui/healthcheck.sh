#!/bin/sh
set -eu
IFS= read -r url < "${DOCKTINEL_RUNTIME_DIR:-/run/docktinel}/ui-health-url"
if [ "${1:-}" = --ready ]; then
    admin=$(sqlite3 -readonly /opt/openvpn-ui/db/data.db "SELECT count(*) FROM user WHERE name='Administrator' AND is_admin=1 AND password<>'';")
    [ "$admin" = 1 ] || { echo "OpenVPN UI administrator was not created" >&2; exit 1; }
fi
exec curl -fsS --connect-timeout 2 --max-time 3 "$url" >/dev/null
