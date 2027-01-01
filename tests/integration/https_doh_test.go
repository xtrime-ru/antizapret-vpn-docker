package integration

import "testing"

func TestHTTPSBlocksPublicAdGuardDoH(t *testing.T) {
	f := newFixture(t, "https", "", "PROXY_CERT_MODE=selfsigned", "PROXY_IP=192.0.2.1",
		"PROXY_SERVICE_1=AdGuard:1443:adguard.antizapret:3000",
		"PROXY_SERVICE_2=Dashboard:444:127.0.0.1:3000")
	f.runtime()
	f.mustExec("sh", "-ec", `
# Stand in for the two upstreams on loopback.
sed -i 's/name adguard.antizapret/name 127.0.0.1/' /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
caddy respond --listen 127.0.0.1:3000 panel >/dev/null 2>&1 &
trap 'kill "$!"' EXIT
curl --retry 2 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:3000/ >/dev/null
status() { curl -ksS --max-time 2 -o /dev/null -w '%{http_code}' -X "$1" "https://127.0.0.1:$2"; }
test "$(status GET '1443/dns-query?dns=test')" = 403
test "$(status POST 1443/dns-query/az-local)" = 403
test "$(status GET 1443/login.html)" = 200
test "$(status GET 444/dns-query)" = 200
`)
}
