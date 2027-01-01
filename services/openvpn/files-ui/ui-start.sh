#!/bin/bash
# Exit immediately if a command exits with a non-zero status
set -e

# Directory where OpenVPN configuration files are stored
cd /opt/
OPENVPN_DIR=$(grep -E "^OpenVpnPath\s*=" openvpn-ui/conf/app.conf | cut -d= -f2 | tr -d '"' | tr -d '[:space:]')
echo "Init. OVPN path: $OPENVPN_DIR"

# Change to the /opt directory
cd /opt/

# Change to the OpenVPN GUI directory
cd /opt/openvpn-ui

# Create the database directory if it does not exist
mkdir -p db

cat << EOF | sponge /etc/environment
OPENVPN_EXTERNAL_IP='${OPENVPN_EXTERNAL_IP:-$(curl -4 -fsS --connect-timeout 2 --max-time 10 https://icanhazip.com)}'
OPENVPN_LOCAL_IP_RANGE='${OPENVPN_LOCAL_IP_RANGE:-"10.1.165.0"}'
AZ_SUBNET=${AZ_SUBNET:-"14.16.0.0"}
DOCKER_SUBNET=${DOCKER_SUBNET}
OPENVPN_DNS='${OPENVPN_DNS:-"14.16.0.1"}'
NIC='$(ip -4 route | grep default | grep -Po '(?<=dev )(\S+)' | head -1)'
OVDIR='${OVDIR:-"/etc/openvpn"}'
EOF
source /etc/environment
[ -n "$OPENVPN_EXTERNAL_IP" ] || { echo "Cannot determine public IP; set OPENVPN_EXTERNAL_IP" >&2; exit 1; }

ln -sf /etc/environment /etc/profile.d/environment.sh

if [ ! -f /opt/openvpn-ui/db/data.db ]; then
    cp /opt/openvpn-ui/init.db /opt/openvpn-ui/db/data.db

    sqlite3 /opt/openvpn-ui/db/data.db <<EOS
        update o_v_config set
            route = '#route ${OPENVPN_LOCAL_IP_RANGE} 255.255.255.0'
        where profile = 'default';
EOS
    [ $? -gt 0 ] && echo "SQLite migration failed" && exit 1
fi

sqlite3 /opt/openvpn-ui/db/data.db <<EOS
    update settings set m_i_network='unix', m_i_address='/etc/openvpn/run/management.sock' where profile='default';
    update o_v_config set management='/etc/openvpn/run/management.sock unix' where profile='default';
    update o_v_client_config set server_address = '${OPENVPN_EXTERNAL_IP}' where profile = 'default';
    update o_v_config set
        server = 'server ${OPENVPN_LOCAL_IP_RANGE} 255.255.255.0',
        d_n_s_server1 = 'push "dhcp-option DNS ${OPENVPN_DNS}"',
        push_route = 'push "route ${AZ_SUBNET} 255.252.0.0"'
    where profile = 'default';

    with options(line) as (values
        ('float'),
        ('local * 1194 udp'),
        ('local * 1194 tcp')
    ), missing(value) as (
        select group_concat(line, char(10)) from options
        where instr(char(10) || replace(
            (select custom_opt_two from o_v_config where profile = 'default'),
            char(13), ''
        ) || char(10), char(10) || line || char(10)) = 0
    )
    update o_v_config
    set custom_opt_two = custom_opt_two ||
        case when custom_opt_two = '' or substr(custom_opt_two, -1) = char(10) then '' else char(10) end ||
        (select value from missing)
    where profile = 'default' and (select value from missing) is not null;
EOS
[ $? -gt 0 ] && echo "SQLite migration failed" && exit 1

# The UI creates the built-in administrator by name only when it is absent.
# Let it generate its own password hash. Never remove a conflicting account.
db=/opt/openvpn-ui/db/data.db
admin=""
has_users=$(sqlite3 "$db" "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='user';")
if [[ "$has_users" == 1 ]]; then
    admin=$(sqlite3 "$db" "SELECT id FROM user WHERE name='Administrator' AND is_admin=1;")
fi
if [[ -z "$OPENVPN_ADMIN_PASSWORD" ]]; then
    : "${admin:?Set OPENVPN_ADMIN_PASSWORD for initial OpenVPN UI setup}"
elif [[ "$has_users" == 1 ]]; then
    login=${OPENVPN_ADMIN_USERNAME:-admin}
    login=${login//\'/\'\'}
    conflict=$(sqlite3 "$db" "SELECT count(*) FROM user
        WHERE (id=1 OR name='Administrator' OR login='$login' OR email='root@localhost')
          AND NOT (id=1 AND name='Administrator' AND is_admin=1);")
    [[ "$conflict" == 0 ]] || { echo "OpenVPN administrator conflicts with an existing account" >&2; exit 1; }
    sqlite3 "$db" "DELETE FROM user WHERE id=1 AND name='Administrator' AND is_admin=1;"
fi
echo "OpenVPN UI configuration prepared"

port=$(awk -F= '/^[[:space:]]*httpport[[:space:]]*=/ {gsub(/[[:space:]"\r]/, "", $2); print $2; exit}' conf/app.conf)
printf 'http://127.0.0.1:%s/login\n' "${port:-8080}" > "${DOCKTINEL_RUNTIME_DIR:-/run/docktinel}/ui-health-url"
