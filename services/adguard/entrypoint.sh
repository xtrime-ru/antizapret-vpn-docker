#!/usr/bin/env bash

INIT_FILE="/dev/shm/.inited"

ADGUARDHOME_PORT=${ADGUARDHOME_PORT:-"3000"}
ADGUARDHOME_USERNAME=${ADGUARDHOME_USERNAME:-"admin"}
MAINTENANCE_USERNAME="zz-docktinel"
MAINTENANCE_PASSWORD_HASH=""
if [[ $ADGUARDHOME_USERNAME == "$MAINTENANCE_USERNAME" ]]; then
    echo "Error: $MAINTENANCE_USERNAME is reserved for maintenance" >&2
    exit 1
fi
if [[ -n $ADGUARDHOME_PASSWORD ]]; then
    ADGUARDHOME_PASSWORD_HASH=$(htpasswd -B -C 10 -n -b "$ADGUARDHOME_USERNAME" "$ADGUARDHOME_PASSWORD") || exit 1
    ADGUARDHOME_PASSWORD_HASH=${ADGUARDHOME_PASSWORD_HASH#*:}
else
    : "${ADGUARDHOME_PASSWORD_HASH:?Set ADGUARDHOME_PASSWORD or ADGUARDHOME_PASSWORD_HASH}"
    # Basic Auth needs a password. Keep the administrator's hash unchanged.
    MAINTENANCE_PASSWORD=$(set -o pipefail; head -c 32 /dev/urandom | base64) || exit 1
    (umask 077 && printf '%s\n' "$MAINTENANCE_USERNAME:$MAINTENANCE_PASSWORD" > /dev/shm/.maintenance_login) || exit 1
    MAINTENANCE_PASSWORD_HASH=$(htpasswd -B -C 10 -n -b "$MAINTENANCE_USERNAME" "$MAINTENANCE_PASSWORD") || exit 1
    MAINTENANCE_PASSWORD_HASH=${MAINTENANCE_PASSWORD_HASH#*:}
fi

cp -n /root/AdGuardHome.yaml /opt/adguardhome/conf/AdGuardHome.yaml

ADGUARD_ADDRESS=$(echo "$ROUTES" | tr -d '[:space:]' | tr ';' '\n' | sed -n 's/^adguard://p' | head -n1)
if [[ ! "$ADGUARD_ADDRESS" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]]; then
    echo "Error: ROUTES must contain adguard:<ipv4-address>;" >&2
    exit 1
fi

iptables -t nat -A PREROUTING -d "$ADGUARD_ADDRESS" -j DNAT --to-destination 127.0.0.1

source /root/dependencies.sh
echo "Waiting up to 60s for dependency DNS registration..."
wait_for_dependencies 60

CONFIG_LOCAL=$(curl -fsS --connect-timeout 2 --max-time 5 "http://az-local.antizapret/config-md5/" || echo "")
CONFIG_MD5="$CONFIG_LOCAL"
AZ_WORLD_CLIENT_IDS='["az-world"]'
if [ "$AZ_WORLD_ENABLED" = "1" ]; then
    CONFIG_WORLD=$(curl -fsS --connect-timeout 2 --max-time 5 "http://az-world.antizapret/config-md5/" || echo "")
    CONFIG_MD5="$CONFIG_LOCAL $CONFIG_WORLD"
    AZ_WORLD_CLIENT_IDS=$(jq -nc --arg ip "$AZ_WORLD_HOST" '["az-world", $ip] | map(select(. != ""))')
fi
echo "$CONFIG_MD5" > /dev/shm/.config_md5

function ensure_filter () {
    local filter_url="$1"
    local filter_name="$2"
    local filter_id

    if FILTER_URL="$filter_url" yq -e '.filters[] | select(.url == strenv(FILTER_URL))' /opt/adguardhome/conf/AdGuardHome.yaml >/dev/null; then
        return
    fi

    filter_id=$(yq -r '([.filters[].id] | max // 0) + 1' /opt/adguardhome/conf/AdGuardHome.yaml)
    FILTER_URL="$filter_url" FILTER_NAME="$filter_name" FILTER_ID="$filter_id" yq -i '
        .filters += [{
            "enabled": true,
            "url": strenv(FILTER_URL),
            "name": strenv(FILTER_NAME),
            "id": env(FILTER_ID)
        }]
    ' /opt/adguardhome/conf/AdGuardHome.yaml || exit 1
    : > /dev/shm/.config_md5
}

function migrate_filter () {
    local old_url="$1"
    local new_url="$2"

    if ! FILTER_OLD="$old_url" yq -e '.filters[] | select(.url == strenv(FILTER_OLD))' /opt/adguardhome/conf/AdGuardHome.yaml >/dev/null 2>&1; then
        return
    fi

    FILTER_OLD="$old_url" FILTER_NEW="$new_url" yq -i '
        (.filters[] | select(.url == strenv(FILTER_OLD)) | .url) = strenv(FILTER_NEW)
    ' /opt/adguardhome/conf/AdGuardHome.yaml || exit 1
    # Let the maintenance job refresh cached rules and clear DNS cache after startup.
    : > /dev/shm/.config_md5
}

migrate_filter 'http://az-local.antizapret/list/?regex=1&allow=0&client=az-resolver&filter_custom=0&filter_dist=0&file=/root/antizapret/config/custom/exclude-hosts-custom.txt' 'http://az-local.antizapret/list/?exclude=1&regex=1&file=/root/antizapret/config/custom/exclude-hosts-custom.txt'
migrate_filter 'http://az-world.antizapret/list/?regex=1&allow=0&client=az-resolver&filter_custom=0&filter_dist=0&file=/root/antizapret/config/custom/exclude-hosts-custom.txt' 'http://az-world.antizapret/list/?exclude=1&regex=1&file=/root/antizapret/config/custom/exclude-hosts-custom.txt'

ensure_filter 'http://az-local.antizapret/list/?exclude=1&regex=1&file=/root/antizapret/config/custom/exclude-hosts-custom.txt' 'Excluded Custom Local Rules'
ensure_filter 'http://az-world.antizapret/list/?exclude=1&regex=1&file=/root/antizapret/config/custom/exclude-hosts-custom.txt' 'Excluded Custom World Rules'

ensure_filter 'http://az-local.antizapret/list/?exclude=1&format=v2fly&url=https://xtrime-ru.github.io/antizapret-vpn-docker/lists/exclude.txt' 'Direct Access Rules'
ensure_filter 'http://az-local.antizapret/list/?exclude=1&format=v2fly&url=https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/category-ip-geo-detect' 'Direct Access Rules - IP Checkers'

# Replace only the old bundled Steam/Rockstar upstream; retain user upstreams.
yq -i 'del(.dns.upstream_dns[] | select(. == "[/steampipe.akamaized.net/rockstargames.com/]https://cloudflare-dns.com/dns-query"))' /opt/adguardhome/conf/AdGuardHome.yaml || exit 1

# AdGuard's migration to schema 34 replaces http.doh with the legacy TLS flag.
# Set that flag before startup; let AdGuard migrate the remaining configuration.
ADGUARD_SCHEMA_VERSION=$(yq '.schema_version // 0' /opt/adguardhome/conf/AdGuardHome.yaml) || exit 1
if [ "$ADGUARD_SCHEMA_VERSION" -lt 34 ]; then
    yq -i '.tls.allow_unencrypted_doh = true' /opt/adguardhome/conf/AdGuardHome.yaml || exit 1
fi

# Compare encoded rules so yq treats the asterisk literally.
ADGUARDHOME_PORT="$ADGUARDHOME_PORT" \
ADGUARDHOME_USERNAME="$ADGUARDHOME_USERNAME" \
ADGUARDHOME_PASSWORD_HASH="$ADGUARDHOME_PASSWORD_HASH" \
MAINTENANCE_USERNAME="$MAINTENANCE_USERNAME" \
MAINTENANCE_PASSWORD_HASH="$MAINTENANCE_PASSWORD_HASH" \
AZ_LOCAL_HOST="$AZ_LOCAL_HOST" \
AZ_WORLD_CLIENT_IDS="$AZ_WORLD_CLIENT_IDS" \
COREDNS_HOST="$COREDNS_HOST" \
yq -i '
    (.dns.upstream_dns[] | select(. == "coredns")) = "coredns.antizapret" |
    .dns.upstream_timeout = "5s" |
    .dns.aaaa_disabled = false |
    "||*^$dnstype=AAAA,dnsrewrite=NOERROR;;,client=~az-resolver,important" as $aaaa |
    (.user_rules | select(any_c(@base64 == ($aaaa | @base64)) | not)) += [$aaaa] |
    .dns.fallback_dns = (.dns.fallback_dns // []) |
    (.dns.fallback_dns | select(length == 0)) = ["https://1.1.1.1/dns-query", "https://8.8.8.8/dns-query"] |
    .dns.fallback_dns = ((.dns.fallback_dns + ["[/*.antizapret/]127.0.0.11"]) | unique) |
    .http.address = "0.0.0.0:" + strenv(ADGUARDHOME_PORT) |
    .http.doh.insecure_enabled=true |
    .dns.use_private_ptr_resolvers=false |
    .dns.local_ptr_upstreams=[] |
    .users |= map(select(.name != strenv(MAINTENANCE_USERNAME))) |
    .users[0].name=strenv(ADGUARDHOME_USERNAME) |
    .users[0].password=strenv(ADGUARDHOME_PASSWORD_HASH) |
    .users |= unique_by(.name) |
    with(select(strenv(MAINTENANCE_PASSWORD_HASH) != "");
        .users += [{"name": strenv(MAINTENANCE_USERNAME), "password": strenv(MAINTENANCE_PASSWORD_HASH)}]) |
    (.clients.persistent[] | select(.name == "az-local") | .ids) = (["az-local", strenv(AZ_LOCAL_HOST)] | map(select(. != ""))) |
    (.clients.persistent[] | select(.name == "az-world") | .ids) = env(AZ_WORLD_CLIENT_IDS) |
    (.clients.persistent[] | select(.name == "coredns") | .ids) = (["coredns", strenv(COREDNS_HOST)] | map(select(. != ""))) |
    (.user_rules[] | select(@base64 == ("||*^$dnsrewrite=SERVFAIL,client=az-local" | @base64))) = "||*^$dnsrewrite=REFUSED,client=az-local" |
    (.user_rules[] | select(@base64 == ("||*^$dnsrewrite=SERVFAIL,client=az-world" | @base64))) = "||*^$dnsrewrite=REFUSED,client=az-world"
    ' /opt/adguardhome/conf/AdGuardHome.yaml || exit 1

if ! yq -e '.clients.persistent[] | select(.name == "az-resolver")' /opt/adguardhome/conf/AdGuardHome.yaml >/dev/null; then
    AZ_LOCAL_UPSTREAMS=$(yq -o=json '.clients.persistent[] | select(.name == "az-local") | .upstreams' /opt/adguardhome/conf/AdGuardHome.yaml) || exit 1
    AZ_LOCAL_UPSTREAMS="$AZ_LOCAL_UPSTREAMS" yq -i '
        .clients.persistent += [{
            "name": "az-resolver",
            "ids": ["az-resolver"],
            "tags": [],
            "upstreams": env(AZ_LOCAL_UPSTREAMS),
            "use_global_settings": true,
            "use_global_blocked_services": true
        }]
    ' /opt/adguardhome/conf/AdGuardHome.yaml || exit 1
fi

sed -i 's/antizapret-vpn-docker\/v5/antizapret-vpn-docker\/v6/g' /opt/adguardhome/conf/AdGuardHome.yaml

source /root/dns-reload.sh
dependency_snapshot "$AZ_LOCAL_HOST" "$AZ_WORLD_HOST" "$COREDNS_HOST" > /dev/shm/.dns_dependencies
touch "$INIT_FILE"
exec /opt/adguardhome/AdGuardHome "$@"
