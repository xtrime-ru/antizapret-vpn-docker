#!/bin/bash

set -e
set -x

IPV6_ENABLED=${IPV6_ENABLED:-0}
WARP_PROTOCOL=${WARP_PROTOCOL:-WireGuard}
WARP_PORT=${WARP_PORT:-500}

DOCKER_SUBNET="$(ipcalc "$(ip -4 addr show dev eth0 | awk '$1=="inet" {print $2; exit}')" | awk '/Network:/ {print $2}')"

# save DNS variables to /etc/default/antizapret
# in order to systemd services can access them
cat << EOF | sponge /etc/default/antizapret
PYTHONUNBUFFERED=1
DOCKER_SUBNET=${DOCKER_SUBNET}
DNS=${DNS:-"127.0.0.1"}
CLIENT=${CLIENT:-"az-local"}
DOALL_DISABLED=${DOALL_DISABLED:-""}
IPTABLES_SAVE_DISABLED=${IPTABLES_SAVE_DISABLED:-""}
WARP_ENABLED=${WARP_ENABLED:-"0"}
ZAPRET_ENABLED=${ZAPRET_ENABLED:-"0"}
export ZAPRET_CONFIG='${ZAPRET_CONFIG:-"/opt/zapret2/config/zapret.conf"}'
IPS_URL='${IPS_URL:-""}'
IPS_WORLD_URL='${IPS_WORLD_URL:-""}'
ASN_URL='${ASN_URL:-""}'
ASN_WORLD_URL='${ASN_WORLD_URL:-""}'
ASN_FILES='${ASN_FILES:-""}'
AZ_SUBNET=${AZ_SUBNET:-"14.16.0.0/15"}
LC_ALL=C.UTF-8
EOF
source /etc/default/antizapret
# autoload vars when logging in into shell with 'bash -l'
ln -sf /etc/default/antizapret /etc/profile.d/antizapret.sh

# creating custom hosts files if they have not yet been initialized
for file in $(echo {exclude,include}-{hosts,ips,ips-world,asn,asn-world}-custom.txt); do
    path=/root/antizapret/config/custom/$file
    [ ! -f $path ] && touch $path
done

mkdir -p /root/antizapret/result
for file in ips ips-world asn asn-world; do
    path=/root/antizapret/result/$file.txt
    [ ! -f $path ] && touch $path
done

function generated_lists_available () {
    [ -z "${IPS_URL:-}" ] || [ -s /root/antizapret/result/ips.txt ] || return 1
    [ -z "${IPS_WORLD_URL:-}" ] || [ -s /root/antizapret/result/ips-world.txt ] || return 1
    [ -z "${ASN_URL:-}" ] || [ -s /root/antizapret/result/asn.txt ] || return 1
    [ -z "${ASN_WORLD_URL:-}" ] || [ -s /root/antizapret/result/asn-world.txt ] || return 1
}

. /usr/local/lib/docktinel/state.sh
checksum_files /root/antizapret/result/* /root/antizapret/config/custom/* > /dev/shm/.config_md5

# Prepare iptables for dnsmap.py
CHAIN=dnsmap
# Never send unmapped VIPs to the uplink. The first host is reserved for DNS.
dns_address=$(ipcalc "$AZ_SUBNET" | awk '/HostMin:/ {print $2}')
for hook in FORWARD OUTPUT; do
    iptables -A "$hook" -d "$AZ_SUBNET" ! -o tundra \
        -m conntrack ! --ctstate DNAT ! --ctorigdst "$dns_address" -j DROP
done
iptables -t nat -N "$CHAIN"
iptables -t nat -A PREROUTING -d "${AZ_SUBNET}" -j "$CHAIN"
iptables -t nat -A OUTPUT -d "${AZ_SUBNET}" -j "$CHAIN"
for eth in $(ip link | grep -oE "eth[0-9]"); do
    iptables -t nat -A POSTROUTING -o "$eth" -j MASQUERADE
done

HOSTNAME=$(hostname -s)
IPTABLES_SAVE="/root/antizapret/iptables/$HOSTNAME.rules"

set +x
if [ "$IPTABLES_SAVE_DISABLED" != "1" ] && [ -f "$IPTABLES_SAVE" ]; then
  if [ "$IPV6_ENABLED" != 1 ] && grep -q 'dnsmap:siit:' "$IPTABLES_SAVE"; then
    sed -i '/dnsmap:siit:/d' "$IPTABLES_SAVE"
  fi
  LINES=$(wc -l < "$IPTABLES_SAVE")
  echo "restoring iptables rules: $LINES"
  if [ "$LINES" -gt 130000 ]; then
    echo "iptables-save too big. removing old file."
    rm -rf "$IPTABLES_SAVE"
  else
    IPTABLES_RESTORE_FILE=$(mktemp)
    {
      printf '*nat\n'
      grep -E "^-A $CHAIN " "$IPTABLES_SAVE" || true
      printf 'COMMIT\n'
    } > "$IPTABLES_RESTORE_FILE"

    if iptables-restore --noflush "$IPTABLES_RESTORE_FILE"; then
      echo "iptables rules restored"
    else
      echo "cant restore iptables rules"
    fi
    rm -f "$IPTABLES_RESTORE_FILE"
  fi
fi
set -x

if [ "$ZAPRET_ENABLED" = "1" ]; then
    if [ -s "$ZAPRET_CONFIG" ]; then
        # Regenerate only known, unmodified bundled configs; keep custom rules.
        case "$(md5sum < "$ZAPRET_CONFIG" | awk '{print $1}')" in
            5f71da81191ae869d849ed4f11576c56|0c7a96834a14bde6258d1dc283787b4e|c1c4af3a708375336a0c2af953d4d3c6|12297f4db14c2e1c13ca254901cd3853|daf37377faa1ee86efee404d448433d3|b003a523e159ab428102d8a5ceb9734d|65c0a2f4e1803849fce07637aa2cc56c|b3646b00464e8730b0572b61b86f200a)
                echo "Replacing old default zapret2 config: $ZAPRET_CONFIG"
                rm -f -- "$ZAPRET_CONFIG"
                ;;
        esac
    fi
    if [ ! -s "$ZAPRET_CONFIG" ]; then
        mkdir -p "$(dirname "$ZAPRET_CONFIG")"
        cp /root/zapret2/config.default "$ZAPRET_CONFIG"
    fi
    /opt/zapret2/init.d/sysv/zapret2 start
    touch /dev/shm/.zapret_started
fi

if [ "$WARP_ENABLED" = "1" ]; then
    mkdir -p /dev/net /run/dbus /var/lib/cloudflare-warp
    [ -e /dev/net/tun ] || mknod /dev/net/tun c 10 200
    rm -f /run/dbus/pid
    dbus-daemon --config-file=/usr/share/dbus-1/system.conf
    warp-svc --accept-tos &

    timeout 30 bash -c 'until warp-cli --accept-tos status >/dev/null 2>&1; do sleep 1; done'

    warp_read_config() {
        python3 - <<'PY'
import json
with open('/var/lib/cloudflare-warp/conf.json') as f:
    config = json.load(f)
print(config['tunnel_key_data']['tunnel_type'], config['endpoints'][0]['v4'].rsplit(':', 1)[0])
PY
    }

    warp-cli --accept-tos disconnect
    [ -f /var/lib/cloudflare-warp/reg.json ] || warp-cli --accept-tos registration new
    read -r warp_previous_protocol warp_endpoint < <(warp_read_config)
    warp-cli --accept-tos tunnel protocol set "$WARP_PROTOCOL"
    if [ "$warp_previous_protocol" != "${WARP_PROTOCOL,,}" ]; then
        echo "Re-registering WARP: $warp_previous_protocol -> $WARP_PROTOCOL"
        warp-cli --accept-tos registration delete
        warp-cli --accept-tos registration new
        read -r warp_previous_protocol warp_endpoint < <(warp_read_config)
    fi
    if [ "$WARP_PORT" = 0 ]; then
        warp-cli --accept-tos tunnel endpoint reset
    else
        warp-cli --accept-tos tunnel endpoint set "$warp_endpoint:$WARP_PORT"
    fi
    if [ "$WARP_PROTOCOL" = MASQUE ]; then
        warp-cli --accept-tos tunnel masque-options set h3-with-h2-fallback
    fi
    warp-cli --accept-tos mode tunnel_only
    while read -r nameserver; do
        warp-cli --accept-tos tunnel ip add "$nameserver" || true
    done < <(awk '$1 == "nameserver" {print $2}' /etc/resolv.conf)
    warp-cli --accept-tos connect
    timeout --kill-after=5s 30 bash -c 'until warp-cli --accept-tos status | grep -q "^Status update: Connected$"; do sleep 1; done'

    iptables -t nat -A POSTROUTING -o CloudflareWARP -j MASQUERADE
    iptables -t mangle -A FORWARD -o CloudflareWARP -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
fi

if ! timeout --foreground --kill-after=5s 5m /usr/bin/doall --defer-update; then
    if generated_lists_available; then
        echo 'doall failed during startup, continuing with existing lists'
    else
        echo 'doall failed during startup and no generated lists are available'
        exit 1
    fi
fi

set -- --tcp -a 0.0.0.0 --iprange "$AZ_SUBNET" --asn-file "$ASN_FILES"
if [ "$IPV6_ENABLED" = 1 ]; then
    prefix=fd64::/96
    die() { echo "$*" >&2; exit 1; }
    grep -qx 1 /proc/sys/net/ipv6/conf/all/forwarding ||
        die 'IPV6_ENABLED=1 requires net.ipv6.conf.all.forwarding=1'
    # Local route lookup only. No packets are sent to the documentation address.
    dev=$(ip -6 route get 2001:db8::1 | awk '{for(i=1;i<NF;i++) if($i=="dev") {print $(i+1); exit}}')
    [ -n "$dev" ] || die 'IPV6_ENABLED=1 requires an IPv6 route'
    if [ "$WARP_ENABLED" = 1 ]; then
        [ "$dev" = CloudflareWARP ] || die "Expected IPv6 via CloudflareWARP, got $dev"
        # Keep virtual destinations and ICMP from the translator on Tundra.
        ip rule add priority 100 to "$AZ_SUBNET" lookup main
        ip rule add priority 100 to 192.0.0.8 lookup main
        ip -6 rule add priority 100 to "$prefix" lookup main
    fi
    read -r mtu < "/sys/class/net/$dev/mtu"

    # Compose passes the device through. Swarm needs a device node in the task.
    if [ ! -c /dev/net/tun ]; then
        mkdir -p /dev/net
        mknod -m 0666 /dev/net/tun c 10 200
    fi
    tundra-nat64 mktun
    ip link set dev tundra up
    ip6tables -I FORWARD -d "$prefix" -j DROP
    ip6tables -I FORWARD -d "$prefix" -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
    ip6tables -I FORWARD -i tundra ! -o "$dev" -j DROP
    ip6tables -t nat -A POSTROUTING -s "$prefix" -o "$dev" -j MASQUERADE
    iptables -t mangle -A FORWARD -o tundra -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
    ip -6 route replace "$prefix" dev tundra
    ip route replace 192.0.0.8/32 dev tundra

    # IPv4 DNAT runs before routing. Send remaining VIPs through Tundra,
    # allowing for the larger IPv6 header on the uplink.
    ip route replace "$AZ_SUBNET" dev tundra mtu "$((mtu - 20))"
    set -- "$@" --tundra
fi
exec /usr/bin/dnsmap "$@"
