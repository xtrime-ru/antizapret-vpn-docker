#!/bin/bash
# Print one generated list: custom and distribution entries without the excluded ones.
# Run from the directory that contains config/.
set -euo pipefail
export LC_ALL=C.UTF-8

name=${1:?Pass ips, ips-world, asn or asn-world}
scripts=$(dirname "$(readlink -f "$0")")

# A distribution file is absent when its URL is disabled; custom files can be deleted.
optional() {
    [ ! -f "$1" ] || cat "$1"
}

entries() {
    optional "config/custom/include-$name-custom.txt"
    echo
    optional "config/include-$name-dist.txt"
}

# An empty pattern matches every line, and grep rejects all patterns because of a
# broken one, so drop both kinds of lines.
exclusions() {
    local pattern status
    optional "config/custom/exclude-$name-custom.txt" | awk -f "$scripts/sanitize-asn-lists.awk" \
        | while IFS= read -r pattern; do
            status=0
            grep "$@" -e "$pattern" /dev/null 2>/dev/null || status=$?
            if ((status < 2)); then
                printf '%s\n' "$pattern"
            else
                echo "Ignoring invalid pattern in exclude-$name-custom.txt: $pattern" >&2
            fi
        done
}

# Having nothing left is a valid result.
without_excluded() {
    local status=0
    grep -v "$@" -f <(exclusions "$@") || status=$?
    ((status < 2))
}

case "$name" in
    ips|ips-world)
        # Exclusions match entries as they are written, before normalization.
        entries | awk -f "$scripts/sanitize-lists.awk" | without_excluded -E \
            | awk -f "$scripts/normalize-networks.awk" | sort -u
        ;;
    asn|asn-world)
        entries | awk -f "$scripts/sanitize-asn-lists.awk" | without_excluded -i -F -w \
            | sort -f | uniq -i
        ;;
    *)
        echo "Unknown list: $name" >&2
        exit 2
        ;;
esac
