package integration

import (
	"context"
	"testing"

	"github.com/moby/moby/api/types/container"
	"github.com/moby/moby/client"
)

func TestAntizapretStartsBeforeAPIWithEmptyASN(t *testing.T) {
	f := fixtureWithHost(t, "antizapret", `
mkdir -p /root/antizapret/config/custom
printf '\n' > /tmp/asn.txt
exec /usr/local/lib/docktinel/entrypoint sh -c 'exec /init.sh > /tmp/startup.log'`, &container.HostConfig{
		CapAdd: []string{"NET_ADMIN"},
	}, "ASN_URL=file:///tmp/asn.txt", "ASN_FILES=/root/antizapret/result/asn.txt", "IPTABLES_SAVE_DISABLED=1")
	f.runtime()
	f.mustExec("grep", "-Fx", "Rules updated", "/tmp/startup.log")
	f.mustExec("awk", "NF {exit 1}", "/root/antizapret/result/asn.txt")
	f.mustExec("curl", "--retry", "3", "--retry-connrefused", "-fsS", "http://127.0.0.1/config-md5/")
}

func TestAntizapretDoallRecoversAfterSIGKILL(t *testing.T) {
	f := newFixture(t, "antizapret", `
cd /root/antizapret
mkdir -p result
if [ ! -f result/.doall_owner ]; then
    printf 'old-token az-world\n' > result/.doall_owner
    exec 9>>result/.doall_owner.lock
    flock 9
    touch result/.locked
    exec sleep infinity
fi
printf 'CLIENT=az-local\nDOALL_DISABLED=\n' > /etc/default/antizapret
printf '#!/bin/sh\nexit 0\n' > download.sh
cat > parse.sh <<'SH'
#!/bin/sh
printf '192.0.2.0/24\n' > result/ips.txt
SH
chmod +x download.sh parse.sh
/usr/bin/doall --defer-update
exec sleep infinity
`)
	eventually(t, func(ctx context.Context) (int, error) {
		_, code, err := f.exec(ctx, "test", "-f", "/root/antizapret/result/.locked")
		return code, err
	}, func(code int) bool { return code == 0 })
	f.mustExec("sh", "-ec", "if flock -n /root/antizapret/result/.doall_owner.lock true; then exit 1; fi")
	if _, err := f.cli.ContainerKill(t.Context(), f.id, client.ContainerKillOptions{Signal: "SIGKILL"}); err != nil {
		t.Fatal(err)
	}
	if code := f.waitExit(); code != 137 {
		t.Fatalf("container exit code = %d, want 137", code)
	}
	if _, err := f.cli.ContainerStart(t.Context(), f.id, client.ContainerStartOptions{}); err != nil {
		t.Fatal(err)
	}
	eventually(t, func(ctx context.Context) (string, error) {
		output, _, err := f.exec(ctx, "cat", "/root/antizapret/result/ips.txt")
		return output, err
	}, func(output string) bool { return output == "192.0.2.0/24\n" })
}

func TestAntizapretGeneratedListMarkers(t *testing.T) {
	f := newFixture(t, "antizapret", "exec sleep infinity")
	f.mustExec("bash", "-euo", "pipefail", "-c", `
. /usr/local/lib/docktinel/state.sh
mkdir -p /root/antizapret/result
cd /root/antizapret
printf '192.0.2.0/24\n' > result/ips-test.txt
printf 'route\n' > result/openvpn-blocked-ranges.txt
./scripts/publish-state.sh
expected=$(checksum_files result/ips*)
[[ "$(config_checksum result/.ips-md5 result/ips*)" == "$expected" ]]
metadata=$(files_metadata result/.ips-md5)
./scripts/publish-state.sh
[[ "$(files_metadata result/.ips-md5)" == "$metadata" ]]
# Consumers use the committed marker, with no reads of the large lists.
cat() { return 99; }
[[ "$(config_checksum result/.ips-md5 result/ips*)" == "$expected" ]]
unset -f cat
printf '203.0.113.0/24\n' >> result/ips-test.txt
./scripts/publish-state.sh
[[ "$(config_checksum result/.ips-md5 result/ips*)" != "$expected" ]]
# Old volumes still work; malformed markers must fail rather than pass health.
rm result/.ips-md5
[[ "$(config_checksum result/.ips-md5 result/ips*)" == "$(checksum_files result/ips*)" ]]
printf invalid > result/.ips-md5
if config_checksum result/.ips-md5 result/ips*; then exit 1; fi
`)
}

func TestAntizapretRefreshStateMetadataAndFailedUpdateRetry(t *testing.T) {
	f := newFixture(t, "antizapret", "exec sleep infinity")
	f.mustExec("bash", "-euo", "pipefail", "-c", `
mkdir -p /root/antizapret/result /root/antizapret/config/custom /etc/default /tmp/mock
: > /etc/default/antizapret
printf initial > /root/antizapret/result/test.txt
cat > /tmp/mock/doall <<'SH'
#!/bin/sh
echo called >> /tmp/generations
SH
cat > /tmp/mock/curl <<'SH'
#!/bin/sh
[ "$1" = --noproxy ] && [ "$2" = '*' ] || exit 98
if [ -f /tmp/change-on-update ]; then
    printf replacement > /root/antizapret/config/custom/new.txt
    rm /tmp/change-on-update
fi
[ ! -f /tmp/fail-api ]
SH
chmod +x /tmp/mock/*
export PATH=/tmp/mock:$PATH
/refresh-state.sh
[[ "$(wc -l < /tmp/generations)" == 1 ]]
# An unchanged snapshot must not read list contents.
cat > /tmp/mock/cat <<'SH'
#!/bin/sh
case "$1" in /root/antizapret/result/*|/root/antizapret/config/custom/*) exit 99;; esac
exec /bin/cat "$@"
SH
chmod +x /tmp/mock/cat
/refresh-state.sh
rm /tmp/mock/cat
# Metadata-only changes do not trigger regeneration.
touch /root/antizapret/result/test.txt
/refresh-state.sh
[[ "$(wc -l < /tmp/generations)" == 1 ]]
cp /dev/shm/.config_metadata /tmp/snapshot
printf changed > /root/antizapret/config/custom/new.txt
touch /tmp/fail-api
if /refresh-state.sh; then exit 1; fi
cmp /dev/shm/.config_metadata /tmp/snapshot
[[ "$(wc -l < /tmp/generations)" == 2 ]]
rm /tmp/fail-api
/refresh-state.sh
[[ "$(wc -l < /tmp/generations)" == 2 ]]
/refresh-state.sh
[[ "$(wc -l < /tmp/generations)" == 2 ]]
cp /dev/shm/.config_metadata /tmp/snapshot
printf another-change > /root/antizapret/config/custom/new.txt
touch /tmp/change-on-update
if /refresh-state.sh; then exit 1; fi
cmp /dev/shm/.config_metadata /tmp/snapshot
[[ "$(wc -l < /tmp/generations)" == 3 ]]
/refresh-state.sh
[[ "$(wc -l < /tmp/generations)" == 4 ]]
rm /root/antizapret/config/custom/new.txt
/refresh-state.sh
[[ "$(wc -l < /tmp/generations)" == 5 ]]
`)
}

func TestAntizapretRefreshStateSettlesWithRealAPI(t *testing.T) {
	// The mocked API in the test above hides changes that /update/ makes itself.
	f := newFixture(t, "antizapret", `mkdir -p /root/antizapret/result /root/antizapret/config/custom
printf 'DOALL_DISABLED=1\n' > /etc/default/antizapret
printf 'example.org\nexample.net\n' > /root/antizapret/config/custom/include-hosts-custom.txt
# Files saved on Windows must not look changed after the API has read them.
printf '^example\\.org$\r\n\r\n' > /root/antizapret/config/custom/exclude-hosts-custom.txt
CLIENT=az-local exec /opt/api/app`)
	eventually(t, func(ctx context.Context) (int, error) {
		_, code, err := f.exec(ctx, "curl", "-fsS", "http://127.0.0.1/config-md5/")
		return code, err
	}, func(code int) bool { return code == 0 })
	f.mustExec("bash", "-euo", "pipefail", "-c", `
list() { curl -fsS 'http://127.0.0.1/list/?file=/root/antizapret/config/custom/include-hosts-custom.txt'; }
/refresh-state.sh
list | grep -Fx '@@||example.net^$dnsrewrite,client=az-local'
if list | grep -F example.org; then exit 1; fi
before=$(curl -fsS http://127.0.0.1/config-md5/)
# The API must not publish the checksum of patterns that it does not use yet.
printf '(\n' > /root/antizapret/config/custom/exclude-hosts-custom.txt
if curl -fsS -X POST http://127.0.0.1/doall/; then exit 1; fi
[[ "$(curl -fsS http://127.0.0.1/config-md5/)" == "$before" ]]
# Remove the exclusion and do what the File Browser hook does.
: > /root/antizapret/config/custom/exclude-hosts-custom.txt
curl -fsS -X POST http://127.0.0.1/doall/ > /dev/null
[[ "$(curl -fsS http://127.0.0.1/config-md5/)" != "$before" ]]
list | grep -Fx '@@||example.org^$dnsrewrite,client=az-local'
/refresh-state.sh
[[ ! -e /dev/shm/.config_prepared_md5 ]]
`)
}

func TestAdGuardBatchedClientsAndCacheClearRetry(t *testing.T) {
	f := newFixture(t, "adguard", "exec sleep infinity", "AZ_WORLD_ENABLED=1")
	f.mustExec("bash", "-euo", "pipefail", "-c", `
mkdir -p /tmp/mock
touch /dev/shm/.inited
printf 'abc abc\n' > /dev/shm/.config_md5
printf '{"local":"192.0.2.10","world":"192.0.2.11","coredns":"192.0.2.20"}\n' > /dev/shm/.dns_dependencies
printf '{"clients":[{"name":"az-local","ids":["az-local"],"use_global_settings":false},{"name":"az-world","ids":["az-world"],"use_global_settings":true},{"name":"coredns","ids":["coredns"]}]}' > /tmp/clients
cat > /tmp/mock/getent <<'SH'
#!/bin/bash
case "$2" in
 az-local.antizapret) cat /tmp/local-address;;
 az-world.antizapret) cat /tmp/world-address;;
 *) exec /usr/bin/getent "$@";;
esac
SH
chmod +x /tmp/mock/getent
echo "192.0.2.10 az-local" > /tmp/local-address
echo "192.0.2.11 az-world" > /tmp/world-address
cat > /tmp/mock/curl <<'SH'
#!/bin/bash
while (($#)); do
 case "$1" in http://*) url=$1;; --data) shift; body=$1;; esac
 shift
done
case "$url" in
 */control/dns_info) echo '{"upstream_dns":["coredns.antizapret"]}';;
 */control/dns_config) :;;
 */control/clients) cat /tmp/clients;;
 */control/clients/update)
  jq -e --argjson update "$body" '
    [.clients[] | select(.name != $update.name) | .ids[]] as $taken |
    all($update.data.ids[]; . as $id | $taken | index($id) == null)
  ' /tmp/clients >/dev/null || exit 22
  printf '%s\n' "$body" >> /tmp/updates
  jq --argjson update "$body" '.clients |= map(if .name == $update.name then $update.data else . end)' /tmp/clients > /tmp/clients.new
  mv /tmp/clients.new /tmp/clients;;
 */control/cache_clear) echo called >> /tmp/clears; [ ! -f /tmp/fail-clear ];;
 */config-md5/) echo abc;;
 *) echo "unexpected API: $url" >&2; exit 22;;
esac
SH
chmod +x /tmp/mock/curl
export PATH=/tmp/mock:$PATH
touch /tmp/fail-clear
if /root/refresh-state.sh; then exit 1; fi
[[ -f /dev/shm/.clients_cache_dirty ]]
[[ "$(wc -l < /tmp/updates)" == 3 ]]
jq -s -e 'length == 3 and .[0].data.use_global_settings == false and .[1].data.use_global_settings == true and .[2].data.ids == ["coredns","192.0.2.20"]' /tmp/updates
rm /tmp/fail-clear
/root/refresh-state.sh
[[ ! -f /dev/shm/.clients_cache_dirty ]]
[[ "$(wc -l < /tmp/updates)" == 3 ]]
[[ "$(wc -l < /tmp/clears)" == 2 ]]

: > /tmp/world-address
/root/refresh-state.sh
jq -e '.clients[] | select(.name == "az-world") | .ids == ["az-world"] and .use_global_settings' /tmp/clients
/root/refresh-state.sh
[[ "$(wc -l < /tmp/updates)" == 4 ]]
echo "192.0.2.44 az-world" > /tmp/world-address
/root/refresh-state.sh
jq -e '.clients[] | select(.name == "az-world") | .ids == ["az-world","192.0.2.44"] and .use_global_settings' /tmp/clients

# Docker may reuse both addresses before the next maintenance run.
echo "192.0.2.44 az-local" > /tmp/local-address
echo "192.0.2.10 az-world" > /tmp/world-address
/root/refresh-state.sh
jq -e '.clients[] | select(.name == "az-local") | .ids == ["az-local","192.0.2.44"]' /tmp/clients
jq -e '.clients[] | select(.name == "az-world") | .ids == ["az-world","192.0.2.10"]' /tmp/clients
`)
}

func TestOcservCertificateCacheInvalidation(t *testing.T) {
	f := newFixture(t, "ocserv", "exec sleep infinity", "HTTPS_CERT_DIR=/tmp/certs")
	f.mustExec("bash", "-euo", "pipefail", "-c", `
mkdir -p /tmp/certs
printf test > /tmp/certs/identity
printf domain > /tmp/certs/identity.type
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=test -keyout /tmp/certs/certificate.key -out /tmp/certs/certificate.crt 2>/dev/null
. /certificate.sh
# A cold-cache tool failure must not poison subsequent checks.
openssl() { return 99; }
if certificate_checksum; then exit 1; fi
unset -f openssl
original=$(certificate_checksum)
openssl() { return 99; }
[[ "$(certificate_checksum)" == "$original" ]]
unset -f openssl
cp /tmp/certs/certificate.key /tmp/key-backup
printf invalid > /tmp/certs/certificate.key
if certificate_checksum; then exit 1; fi
cp /tmp/key-backup /tmp/certs/certificate.key
[[ "$(certificate_checksum)" == "$original" ]]
# Changing identity must invalidate the application snapshot too.
printf changed > /tmp/certs/identity
[[ "$(certificate_checksum)" != "$original" ]]
`)
}

func TestOcservLoadsListsPublishedWhileWaitingForCertificate(t *testing.T) {
	f := fixtureWithHost(t, "ocserv", "exec sleep infinity", &container.HostConfig{
		NetworkMode: "none", CapAdd: []string{"NET_ADMIN"},
	}, "HTTPS_CERT_DIR=/tmp/certs", "CERT_WAIT_TIMEOUT=15")
	f.mustExec("bash", "-euo", "pipefail", "-c", `
ip link add eth0 type dummy
ip addr add 192.0.2.2/24 dev eth0
ip link set eth0 up
result=/opt/antizapret/result
mkdir -p "$result" "$HTTPS_CERT_DIR" /tmp/probe-bin
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=test.example -keyout /tmp/test.key -out /tmp/test.crt 2>/dev/null
printf 'dns\n' > "$HTTPS_CERT_DIR/identity.type"
printf 'test.example\n' > "$HTTPS_CERT_DIR/identity"
cat > /tmp/probe-bin/sleep <<'SH'
#!/bin/sh
touch /tmp/waiting-for-certificate
exec /bin/sleep "$@"
SH
chmod +x /tmp/probe-bin/sleep
PATH="/tmp/probe-bin:$PATH" /ocserv.sh true &
pid=$!
for i in {1..50}; do
    [[ -f /tmp/waiting-for-certificate ]] && break
    sleep 0.1
done
[[ -f /tmp/waiting-for-certificate ]]
printf '192.0.2.0/24\n' > "$result/ips.txt"
md5sum "$result/ips.txt" | cut -d ' ' -f1 > "$result/.ips-md5"
mv /tmp/test.key "$HTTPS_CERT_DIR/certificate.key"
mv /tmp/test.crt "$HTTPS_CERT_DIR/certificate.crt"
wait "$pid"
iptables -t nat -C POSTROUTING -s 10.1.164.0/24 -d 192.0.2.0/24 -j masq_not_local
iptables -t nat -C masq_not_local -p tcp --dport 53 -j RETURN
iptables -t nat -C masq_not_local -p udp --dport 53 -j RETURN
iptables -t nat -C masq_not_local -j MASQUERADE
grep -Fx 'route = 192.0.2.0/24' /run/ocserv/config-per-group/az
cmp "$result/.ips-md5" /dev/shm/.config_md5
/healthcheck.sh
`)
}

func TestAntizapretConfigMD5HTTPUsesDoallPublication(t *testing.T) {
	f := newFixture(t, "antizapret", `
mkdir -p /root/antizapret/config/custom
: > /root/antizapret/config/custom/exclude-hosts-custom.txt
printf 'DOALL_DISABLED=1\n' > /etc/default/antizapret
# API startup must replace a checksum left by an earlier process.
printf stale > /dev/shm/.api_config_md5
exec /opt/api/app
`)
	original := eventually(t, func(ctx context.Context) (string, error) {
		output, _, err := f.exec(ctx, "curl", "-fsS", "http://127.0.0.1/config-md5/")
		return output, err
	}, func(value string) bool { return len(value) == 33 })
	f.mustExec("bash", "-ec", `printf 'test.example\n' > /root/antizapret/config/custom/include-hosts-custom.txt`)
	if got := f.mustExec("curl", "-fsS", "http://127.0.0.1/config-md5/"); got != original {
		t.Fatal("request rehashed unpublished changes")
	}
	f.mustExec("/usr/bin/doall")
	afterDoall := f.mustExec("curl", "-fsS", "http://127.0.0.1/config-md5/")
	if afterDoall == original {
		t.Fatal("doall did not publish new checksum")
	}
	f.mustExec("bash", "-ec", `printf 'another.example\n' >> /root/antizapret/config/custom/include-hosts-custom.txt`)
	f.mustExec("curl", "-fsS", "http://127.0.0.1/update/")
	if got := f.mustExec("curl", "-fsS", "http://127.0.0.1/config-md5/"); got == afterDoall {
		t.Fatal("update did not publish new checksum")
	}
}
