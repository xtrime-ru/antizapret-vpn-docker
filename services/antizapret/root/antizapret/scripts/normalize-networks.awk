# Print canonical IPv4 networks. ocserv, BIRD and some WireGuard clients reject an
# address without a prefix, and one malformed line breaks the whole client config.
{
    fields = split($1, part, "/")
    valid = fields <= 2 && split(part[1], octet, ".") == 4
    address = 0
    for (i = 1; valid && i <= 4; i++) {
        valid = octet[i] ~ /^[0-9]+$/ && octet[i] + 0 <= 255
        address = address * 256 + octet[i]
    }
    prefix = fields == 2 ? part[2] : 32
    if (!valid || prefix !~ /^[0-9]+$/ || prefix + 0 > 32) {
        print "Ignoring invalid IPv4 network: " $1 > "/dev/stderr"
        next
    }
    address -= address % 2 ^ (32 - prefix)
    printf "%d.%d.%d.%d/%d\n", address / 16777216, address / 65536 % 256, address / 256 % 256, address % 256, prefix
}
