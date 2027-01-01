#!/usr/bin/env bash
# Run from the repository root with the three local CI images and docker:29-dind.
# The disposable daemon has no uplink and no access to the host Docker socket.
set -euo pipefail

az=${ANTIZAPRET_TEST_IMAGE:-antizapret-antizapret:ci}
agh=${ADGUARD_TEST_IMAGE:-antizapret-adguard:ci}
core=${COREDNS_TEST_IMAGE:-antizapret-coredns:ci}
lab=$(docker run --rm --pull never -d --privileged --network none -e DOCKER_TLS_CERTDIR= docker:29-dind --storage-driver=overlay2)
trap 'docker rm -f "$lab" >/dev/null' EXIT
docker exec "$lab" sh -ec 'for i in $(seq 1 30); do docker info >/dev/null 2>&1 && exit 0; sleep 1; done; exit 1'
docker image save "$az" "$agh" "$core" | docker exec -i "$lab" docker image load
docker exec "$lab" docker tag "$az" az7-antizapret:e2e
docker exec "$lab" docker tag "$agh" az7-adguard:e2e
docker exec "$lab" docker tag "$core" az7-coredns:e2e
docker cp services/antizapret/docker-compose.yml "$lab:/base.yml"
docker cp services/antizapret/docker-compose.tundra.yml "$lab:/tundra.yml"
docker exec -i "$lab" sh -es <<'LAB'
set -o pipefail
mkdir -p /dev/net
test -c /dev/net/tun || mknod /dev/net/tun c 10 200
ip link add lab0 type dummy
ip addr add 192.0.2.1/24 dev lab0
ip addr add 192.0.2.42/32 dev lab0
ip link set lab0 up
ip -6 addr add 2001:db8::42/128 dev lab0
# The intermediate router sending Packet Too Big has no DNS mapping.
ip -6 addr add 2001:db8:1::1/128 dev lab0
ip -6 route add 2001:db8:1::/64 dev lab0 mtu 1280
sysctl -w net.ipv6.conf.all.forwarding=1
docker network create --ipv6 \
    -o com.docker.network.bridge.name=docker_gwbridge \
    -o com.docker.network.bridge.enable_icc=false docker_gwbridge
docker swarm init --advertise-addr 192.0.2.1 >/dev/null

mkdir -p /lab; cd /lab
cat > origin.py <<'PY'
import socket, threading
from dnslib import DNSRecord, QTYPE, RR, A, AAAA
def dns():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('192.0.2.1', 5353))
    while True:
        packet, client = sock.recvfrom(4096)
        request = DNSRecord.parse(packet)
        q = request.q
        reply = request.reply()
        name = str(q.qname)
        if q.qtype == QTYPE.AAAA and name != 'ipv4.test.':
            address = '2001:db8:1::42' if name == 'mtu.test.' else '2001:db8::42'
            reply.add_answer(RR(q.qname, QTYPE.AAAA, ttl=20, rdata=AAAA(address)))
        if q.qtype == QTYPE.A and name not in ('only.test.', 'mtu.test.'):
            reply.add_answer(RR(q.qname, QTYPE.A, ttl=20, rdata=A('192.0.2.42')))
        sock.sendto(reply.pack(), client)
def udp():
    sock = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    sock.bind(('2001:db8::42', 8080))
    while True:
        data, peer = sock.recvfrom(4096)
        sock.sendto(b'ipv6:' + data, peer)
def tcp(ip):
    sock = socket.socket(socket.AF_INET6 if ':' in ip else socket.AF_INET)
    sock.bind((ip, 8080))
    sock.listen()
    while True:
        conn, peer = sock.accept()
        with conn:
            conn.settimeout(5)
            conn.recv(4096)
            conn.sendall(b'HTTP/1.0 200 OK\r\n\r\n' + peer[0].encode())
threading.Thread(target=dns, daemon=True).start()
threading.Thread(target=udp, daemon=True).start()
threading.Thread(target=tcp, args=('192.0.2.42',), daemon=True).start()
tcp('2001:db8::42')
PY
docker run -d --name origin --network host -v /lab:/lab:ro --entrypoint python3 az7-antizapret:e2e /lab/origin.py
cat > adguard.sh <<'SH'
set -e
CORE=$(getent ahostsv4 core | awk 'NR == 1 {print $1}')
export CORE
yq '.users = [] | .filters = [] | .whitelist_filters = [] |
    .dns.upstream_dns[0] = "127.0.0.1:9" | .dns.upstream_timeout = "1s" |
    .dns.upstream_dns += ["[/dual.test/]" + strenv(CORE)] |
    .dns.fallback_dns = ["192.0.2.1:5353", "[/*.antizapret/]127.0.0.11"] |
    .user_rules += ["@@||dual.test^$dnsrewrite,client=az-local", "@@||ipv4.test^$dnsrewrite,client=az-local"] |
    .clients.persistent[].upstreams = ["192.0.2.1:5353"]' /root/AdGuardHome.yaml >/tmp/agh.yaml
exec /opt/adguardhome/AdGuardHome --no-check-update -c /tmp/agh.yaml -w /tmp
SH

mkdir -p custom
cat > exit.yml <<'YAML'
services:
  az-local:
    hostname: az-local
    extends: {file: /base.yml, service: antizapret}
    volumes: !override
      - /lab/custom:/root/antizapret/config/custom
      - rules:/root/antizapret/iptables
    image: az7-antizapret:e2e
    networks:
      default:
        aliases: [az-local.antizapret]
    environment:
      CLIENT: az-local
      DNS: adguard
      DOALL_DISABLED: "1"
    deploy:
      endpoint_mode: dnsrr
volumes:
  rules:
networks:
  default:
    attachable: true
YAML
cat > bridge.yml <<'YAML'
networks:
  default:
    driver: bridge
    ipam:
      config:
        - subnet: 10.200.0.0/24
YAML

start_compose() {
    docker compose -p lab -f exit.yml -f bridge.yml -f /tundra.yml up -d --pull never --no-build
}
export IPV6_ENABLED=1
start_compose
docker compose -p sw -f exit.yml config |
    docker run --rm -i --network none --entrypoint /usr/bin/compose2swarm az7-antizapret:e2e >stack.yml
docker stack deploy --resolve-image never -c stack.yml sw

wait_exit() {
    for i in $(seq 1 30); do
        if docker exec "$id" grep -qx 1 /sys/class/net/tundra/carrier 2>/dev/null; then
            source6=$(docker exec "$id" ip -6 route get 2001:db8::42 | awk '{for(i=1;i<NF;i++) if($i=="src") {print $(i+1); exit}}')
            test -n "$source6"
            return 0
        fi
        sleep 1
    done
    docker logs "$id" >&2
    exit 1
}

for net in lab_default sw_default; do
    echo "Checking $net"
    if [ "$net" = lab_default ]; then
        id=lab-az-local-1
    else
        for i in $(seq 1 30); do
            id=$(docker ps -q --filter label=com.docker.swarm.service.name=sw_az-local)
            [ -n "$id" ] && break
            sleep 1
        done
        [ -n "$id" ] || { docker service ps --no-trunc sw_az-local; exit 1; }
    fi
    wait_exit
    if [ "$net" = lab_default ]; then
        test "$(docker inspect -f '{{len .NetworkSettings.Networks}}' "$id")" = 1
        docker exec "$id" ip -4 route show default | grep 'dev eth0'
        docker exec "$id" ip -6 route show default | grep 'dev eth0'
        test "$(docker inspect -f '{{.NetworkSettings.Networks.lab_default.GlobalIPv6Address}}' "$id")" = "$source6"
    fi
    docker run -d --network "$net" --name "core-$net" --network-alias core --network-alias coredns.antizapret \
        --entrypoint bash az7-coredns:e2e -ec 'bash /root/config.sh; exec /coredns -conf /Corefile'
    docker run -d --network "$net" --name "agh-$net" --network-alias adguard --network-alias adguard.antizapret \
        -v /lab:/lab:ro --entrypoint sh az7-adguard:e2e /lab/adguard.sh
    docker exec "agh-$net" bash -ec 'source /root/dependencies.sh; wait_for_dependencies 5; test -n "$AZ_LOCAL_HOST"; test -n "$COREDNS_HOST"'
    docker run --rm -i --network "$net" -e NET="$net" -e SOURCE6="$source6" --cap-add NET_ADMIN --entrypoint bash az7-antizapret:e2e -es <<'CLIENT'
set -o pipefail
gw=$(getent ahostsv4 az-local | awk 'NR==1 {print $1}')
agh=$(getent ahostsv4 adguard | awk 'NR==1 {print $1}')
core=$(getent ahostsv4 core | awk 'NR==1 {print $1}')
if [ "$NET" = lab_default ]; then
    test "$(dig @127.0.0.11 az-local.antizapret A +short)" = "$gw"
    test "$(dig @127.0.0.11 az-local.antizapret AAAA +short)" = "$SOURCE6"
fi
# Emulate an IPv4-only client using AdGuard rather than Docker DNS.
ip -6 addr flush dev eth0 scope global
printf 'nameserver %s\n' "$agh" > /etc/resolv.conf
curl --retry 5 --retry-connrefused --max-time 5 -fsS "http://$core:8080/health"
test "$(dig az-local.antizapret A +short)" = "$gw"
test -z "$(dig az-local.antizapret AAAA +short)"
curl -fsS --max-time 5 http://coredns.antizapret:8080/health
ip route replace 14.16.0.0/15 via "$gw"
# The primary resolver deliberately refuses connections. Fallback must still serve
# A, but only the internal az-resolver DoH client can retrieve the origin AAAA.
test "$(dig @192.0.2.1 -p 5353 outside.test AAAA +short)" = 2001:db8::42
test "$(dig outside.test A +short)" = 192.0.2.42
dig outside.test AAAA +noall +comments | grep 'status: NOERROR'
test -z "$(dig outside.test AAAA +short)"
dig @"$gw" outside.test A +noall +comments | grep 'status: REFUSED'
vip=$(dig @"$core" only.test A +short +tries=3 +time=2)
echo "gateway=$gw vip=$vip"
test "$vip" = 14.16.0.2
ipv4=$(dig @"$core" ipv4.test A +short)
test "$ipv4" = 14.16.0.3
# Check both cached and fresh replies through AdGuard, then the client resolver.
expected=$(printf '%s\n%s' "$vip" "$ipv4")
test "$(dig @"$gw" dual.test A +short)" = "$expected"
test "$(dig @"$core" +tcp dual.test A +short)" = "$expected"
test "$(dig dual.test A +short)" = "$expected"
test "$(dig +tcp dual.test A +short)" = "$expected"
test "$(getent ahostsv4 dual.test | awk '/STREAM/ {print $1}')" = "$expected"
test "$(curl -4fsS --max-time 5 http://dual.test:8080)" = "$SOURCE6"
iptables -I OUTPUT -d "$vip" -p tcp --dport 8080 -j REJECT --reject-with tcp-reset
curl -4fsS --max-time 5 http://dual.test:8080 | grep -E '^[0-9.]+$'
iptables -D OUTPUT -d "$vip" -p tcp --dport 8080 -j REJECT --reject-with tcp-reset
echo "dual.test: IPv6 first, IPv4 retry passed"
curl --connect-timeout 3 --max-time 5 -fsS "http://$ipv4:8080" | grep -E '^[0-9.]+$'
peer=$(curl --connect-timeout 3 --max-time 5 -fsS "http://$vip:8080")
echo "TCP origin observed $peer"
test "$peer" = "$SOURCE6"
ping -c1 -W2 "$vip"
python3 - "$vip" "$(dig @"$core" mtu.test A +short)" <<'PY'
import socket, sys
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(3)
endpoint = (sys.argv[1], 8080)
sock.sendto(b'test', endpoint)
assert sock.recvfrom(128) == (b'ipv6:test', endpoint)

# A real ICMPv6 error must update the client's IPv4 path MTU.
sock.setsockopt(socket.IPPROTO_IP, 10, 2)  # IP_MTU_DISCOVER = IP_PMTUDISC_DO
sock.setsockopt(socket.IPPROTO_IP, 11, 1)  # IP_RECVERR
sock.connect((sys.argv[2], 8080))
sock.send(bytes(1360))
_, errors, _, _ = sock.recvmsg(2048, 256, socket.MSG_ERRQUEUE)
assert errors[0][2][5:7] == bytes([3, 4])  # ICMP Fragmentation Needed
assert sock.getsockopt(socket.IPPROTO_IP, 14) == 1260  # IP_MTU
PY
CLIENT
    if [ "$net" = lab_default ]; then
        docker restart "$id"
    else
        previous=$id
        timeout 90 docker service update --force --no-resolve-image --detach=false sw_az-local >/dev/null
        id=$(docker ps -q --filter label=com.docker.swarm.service.name=sw_az-local)
        test -n "$id"
        test "$id" != "$previous"
        echo "Swarm task replaced: $previous -> $id"
    fi
    wait_exit
    # No DNS query after restart. Both addresses must survive from saved rules.
    docker exec "$id" ip -4 route show 14.16.0.0/15 | grep 'dev tundra'
    test "$(docker exec "$id" curl -fsS --max-time 5 http://14.16.0.2:8080)" = "$source6"
    docker exec "$id" curl -fsS --max-time 5 http://14.16.0.3:8080 | grep -E '^[0-9.]+$'
    echo "$net: IPv4 and IPv6 VIPs restored"
    echo "$net: IPv6 egress passed"
done

# Explicitly disabling IPv6 removes only SIIT mappings, even on a dual-stack network.
export IPV6_ENABLED=0
start_compose
docker exec lab-az-local-1 timeout 45 bash -c 'until test -f /dev/shm/.dns_started; do sleep 1; done'
docker exec lab-az-local-1 bash -ec '
    test ! -S /run/tundra.sock
    if grep -q dnsmap:siit: /root/antizapret/iptables/az-local.rules; then exit 1; fi
    if iptables -t nat -S dnsmap | grep -q dnsmap:siit:; then exit 1; fi
    curl -fsS --max-time 5 http://14.16.0.3:8080 | grep -E "^[0-9.]+$"
    test "$(dig @127.0.0.1 dual.test A +short)" = 14.16.0.3
    if curl -fsS --max-time 2 http://14.16.0.2:8080; then exit 1; fi
    iptables -nvL OUTPUT | grep -E "^[ ]*[1-9][0-9]* +[0-9]+ +DROP .*14[.]16[.]0[.]0/15"
' || { docker logs --tail 60 lab-az-local-1; exit 1; }
echo 'IPv4-only restart with saved VIPs passed'

# No SIIT comments remain on the second restart. Check forwarded client traffic too.
docker restart lab-az-local-1
docker exec lab-az-local-1 timeout 45 bash -c 'until test -f /dev/shm/.dns_started; do sleep 1; done'
docker run --rm --network lab_default --cap-add NET_ADMIN --entrypoint bash az7-antizapret:e2e -ec '
    read -r gw _ < <(getent ahostsv4 az-local)
    ip route replace 14.16.0.0/15 via "$gw"
    curl -fsS --max-time 5 http://14.16.0.3:8080 | grep -E "^[0-9.]+$"
    if curl -fsS --max-time 2 http://14.16.0.2:8080; then exit 1; fi
'
docker exec lab-az-local-1 iptables -nvL FORWARD | grep -E '^[ ]*[1-9][0-9]* +[0-9]+ +DROP .*14[.]16[.]0[.]0/15'
echo 'Unmapped VIP blocked after second restart'

# An explicit opt-in without a route must fail instead of silently disabling IPv6.
if docker run --rm --network lab_default --cap-add NET_ADMIN --sysctl net.ipv6.conf.all.forwarding=1 \
    --tmpfs /root/antizapret/config/custom -e IPV6_ENABLED=1 -e DOALL_DISABLED=1 --entrypoint bash az7-antizapret:e2e \
    -ec 'ip -6 route del default; exec timeout 20 /init.sh' >no-route.log 2>&1; then
    exit 1
fi
grep -Fx 'IPV6_ENABLED=1 requires an IPv6 route' no-route.log || { tail -30 no-route.log; exit 1; }
LAB
