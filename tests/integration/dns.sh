#!/usr/bin/env bash
set -euo pipefail

if (( $# == 0 )); then
    bash "$0" compose
    bash "$0" swarm
    exit 0
fi
mode=$1
world_enabled=0
if [[ "$mode" == swarm ]]; then world_enabled=1; fi
echo "Testing DNS in $mode mode"

network=$(docker network create --internal "ci-dns-$$-$RANDOM")
containers=()
cleanup() {
    local status=$? container
    for container in "${containers[@]}"; do
        if ((status != 0)); then docker logs "$container" >&2 || true; fi
        docker rm -f "$container" >/dev/null || true
    done
    docker network rm "$network" >/dev/null || true
}
trap cleanup EXIT

# The internal network uses a deterministic local resolver in place of public DNS.
run_adguard() {
    docker run -d --pull=never --network "$network" --network-alias "$1" \
        -e COREDNS_ADDRESS="${2:-}" --entrypoint /bin/sh "${ADGUARD_TEST_IMAGE:-antizapret-adguard:ci}" -ec '
        mkdir -p /opt/adguardhome/conf /opt/adguardhome/work
        config=/opt/adguardhome/conf/AdGuardHome.yaml
        yq ".users = [] | .filters = [] | .whitelist_filters = [] | .dns.fallback_dns = []" \
            /root/AdGuardHome.yaml > "$config"
        if [ -n "$COREDNS_ADDRESS" ]; then
            yq -i ".dns.upstream_dns = [strenv(COREDNS_ADDRESS)] |
                .clients.persistent |= map(select(.name == \"coredns\")) |
                .clients.persistent[0].ids = [strenv(COREDNS_ADDRESS)] |
                .clients.persistent[0].upstreams = [\"ci-dns-upstream\"]" "$config"
        else
            yq -i ".dns.upstream_dns = [\"127.0.0.1:9\"] |
                .clients.persistent |= map(select(.name == \"az-local\" or .name == \"az-world\" or .name == \"az-resolver\")) |
                .clients.persistent[].upstreams = [\"127.0.0.1:9\"] |
                .user_rules = [
                    \"||ci-direct.test^\$dnsrewrite=192.0.2.42\",
                    \"||ci-direct.test^\$dnsrewrite=REFUSED,client=az-local|az-world|az-resolver,important\"
                ] |
                .filtering.rewrites = [{\"domain\": \"ci-probe.test\", \"answer\": \"192.0.2.42\", \"enabled\": true}]" "$config"
        fi
        exec /opt/adguardhome/AdGuardHome --no-check-update \
            -c "$config" -w /opt/adguardhome/work
    '
}

run_exit() {
    docker run -d --pull=never --network "$network" --cap-add NET_ADMIN "${@:3}" --network-alias "$1.antizapret" -e CLIENT="$1" \
        --entrypoint /bin/sh "${ANTIZAPRET_TEST_IMAGE:-antizapret-antizapret:ci}" -ec '
            iptables -t nat -N dnsmap
            exec /usr/bin/dnsmap --upstream ci-dns-upstream --asn-file /dev/null --iprange "$1"
        ' sh "$2"
}

expect_dns() {
    local answer=$1 domain=${2:-ci-probe.test.} result deadline=$((SECONDS + 30))
    while ((SECONDS < deadline)); do
        result=$(docker exec "$coredns" dig @127.0.0.1 "$domain" A \
            +noall +comments +answer +time=3 +tries=1) || true
        if [[ "$answer" == SERVFAIL && "$result" == *'status: SERVFAIL,'* ]] ||
            awk -v ip="$answer" '$4 == "A" && $5 == ip && $2 > 0 {found=1} END {exit !found}' <<< "$result"; then
            return 0
        fi
        sleep 1
    done
    printf 'Expected %s; last response:\n%s\n' "$answer" "$result" >&2
    return 1
}

address() {
    docker inspect --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$1"
}

coredns=$(docker run -d --pull=never --network "$network" --init -e AZ_WORLD_ENABLED="$world_enabled" \
    --entrypoint /usr/local/lib/docktinel/entrypoint "${COREDNS_TEST_IMAGE:-antizapret-coredns:ci}" \
    /coredns -conf /Corefile)
containers+=("$coredns")
docker exec "$coredns" test ! -e /Corefile

resolver=$(run_adguard ci-dns-upstream)
containers+=("$resolver")
if (( world_enabled )); then
    local_exit=$(run_exit az-local 14.16.0.0/29)
    containers+=("$local_exit")
    primary=$(run_exit az-world 14.18.0.0/29)
    primary_ip=14.18.0.2
    fallback_ip=14.16.0.2
else
    primary=$(run_exit az-local 14.16.0.0/29 --network-alias az-world.antizapret)
    local_exit=$primary
    primary_ip=14.16.0.2
    fallback_ip=192.0.2.42
fi
containers+=("$primary")
adguard=$(run_adguard adguard.antizapret "$(address "$coredns")")
containers+=("$adguard")

expect_dns "$primary_ip"
expect_dns 192.0.2.42 ci-direct.test.
docker exec "$primary" iptables -t nat -C dnsmap -d "$primary_ip" -j DNAT --to-destination 192.0.2.42

# Keep Docker DNS registration intact during both network outages.
drop_dns() {
    docker exec "$primary" iptables -I INPUT -p udp --dport 53 -j DROP
    # Check the first reply, without retrying past an incorrect fallback.
    docker exec "$coredns" dig @127.0.0.1 ci-probe.test. A +time=4 +tries=1 | grep 'status: SERVFAIL,'
}

restore_dns() {
    docker exec "$primary" iptables -D INPUT -p udp --dport 53 -j DROP
    expect_dns "$primary_ip"
}

drop_dns
restore_dns
docker exec "$adguard" nslookup -type=A ci-probe.test. 127.0.0.1 | grep -Fx "Address: $primary_ip"

drop_dns
expect_dns "$fallback_ip"
restore_dns

docker stop -t 1 "$primary" >/dev/null
expect_dns "$fallback_ip"
expect_dns 192.0.2.42 ci-direct.test.
if (( world_enabled )); then
    docker stop -t 1 "$local_exit" >/dev/null
    expect_dns 192.0.2.42
fi

# Restart the test client to discard its cached answer from before the outage.
docker restart -t 1 "$adguard" >/dev/null
expect_dns 192.0.2.42
docker exec "$adguard" nslookup -type=A ci-probe.test. 127.0.0.1 | grep -Fx 'Address: 192.0.2.42'
docker start "$local_exit" >/dev/null
expect_dns 14.16.0.2

docker stop -t 1 "$adguard" >/dev/null
expect_dns 14.16.0.2
docker stop -t 1 "$local_exit" >/dev/null
expect_dns SERVFAIL
docker exec "$coredns" docktinel healthcheck --no-kill

docker start "$adguard" >/dev/null
expect_dns 192.0.2.42
if (( world_enabled )); then
    docker start "$primary" >/dev/null
    expect_dns "$primary_ip"
fi
echo "CoreDNS $mode transient failure, failover and priority recovery passed"
