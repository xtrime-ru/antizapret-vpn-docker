#!/bin/bash
set -ex

HERE="$(dirname "$(readlink -f "${0}")")"
cd "$HERE"
export LC_ALL=C.UTF-8

# Match exclusions before adding /32 so anchored patterns still match bare IPs.
for name in ips ips-world; do
    (
        set -o pipefail
        inputs=()
        for file in "config/custom/include-$name-custom.txt" "config/include-$name-dist.txt"; do
            [[ ! -f $file ]] || inputs+=("$file")
        done
        exclude="config/custom/exclude-$name-custom.txt"
        [[ -f $exclude ]] || exclude=/dev/null
        awk -f scripts/sanitize-asn-lists.awk "$exclude" > temp/.ip-exclusions
        awk -f scripts/sanitize-lists.awk /dev/null "${inputs[@]}" |
            { grep -vE -f temp/.ip-exclusions || [[ $? == 1 ]]; } |
            sed '/\//!s/$/\/32/' | sort -u > "temp/$name.txt"
    )
done
(cat "config/custom/include-asn-custom.txt"; echo ""; cat "config/include-asn-dist.txt") | awk -f scripts/sanitize-asn-lists.awk | (grep -v -i -F -w -f <(awk -f scripts/sanitize-asn-lists.awk config/custom/exclude-asn-custom.txt) || echo "") | sort -f | uniq -i > temp/asn.txt
(cat "config/custom/include-asn-world-custom.txt"; echo ""; cat "config/include-asn-world-dist.txt") | awk -f scripts/sanitize-asn-lists.awk | (grep -v -i -F -w -f <(awk -f scripts/sanitize-asn-lists.awk config/custom/exclude-asn-world-custom.txt) || echo "") | sort -f | uniq -i > temp/asn-world.txt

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
