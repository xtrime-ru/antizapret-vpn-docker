#!/bin/sh
set -eu
set -a
. /etc/environment
set +a
cd /opt/openvpn-ui
export OPENVPN_ADMIN_USERNAME="${OPENVPN_ADMIN_USERNAME:-admin}"
exec ./openvpn-ui
