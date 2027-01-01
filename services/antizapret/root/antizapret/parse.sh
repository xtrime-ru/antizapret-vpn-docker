#!/bin/bash
set -ex

HERE="$(dirname "$(readlink -f "${0}")")"
cd "$HERE"
export LC_ALL=C.UTF-8

# A failure keeps the previously generated lists.
for name in ips ips-world asn asn-world; do
    ./scripts/build-list.sh "$name" > "temp/$name.txt"
done

# Generate OpenVPN route file
echo -n > temp/openvpn-blocked-ranges.txt
set +x
while read -r line
do
    [ -z "$line" ] && continue
    C_NET="$(echo $line | awk -F '/' '{print $1}')"
    C_NETMASK="$(sipcalc -- "$line" | awk '/Network mask/ {print $4; exit;}')"
    echo $"push \"route ${C_NET} ${C_NETMASK}\"" >> temp/openvpn-blocked-ranges.txt
done < <( cat temp/ips*; echo "$DOCKER_SUBNET" )
set -x


(GLOBIGNORE="temp/.*"; mv -f temp/* result)

./scripts/publish-state.sh

exit 0
