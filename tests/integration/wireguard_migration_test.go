package integration

import (
	"strings"
	"testing"
)

func TestWireguardRequiresHostUntilSetupIsComplete(t *testing.T) {
	f := newFixture(t, "wireguard", "exec sleep infinity", "WIREGUARD_PASSWORD=integration-password")
	f.mustExec("bash", "-ec", `
mkdir -p /tmp/bin /etc/wireguard /opt/antizapret/result
echo 192.0.2.0/24 > /opt/antizapret/result/ips.txt
printf '#!/bin/sh\necho "$INIT_HOST" > /tmp/started\n' > /tmp/bin/node
printf '#!/bin/sh\necho "${TEST_IP:-invalid}"\n' > /tmp/bin/curl
chmod +x /tmp/bin/*
export PATH=/tmp/bin:$PATH
cd /etc/wireguard
if /init.sh; then exit 1; fi
test ! -e wg-easy.db
for migration in /app/server/database/migrations/*.sql; do sqlite3 wg-easy.db < "$migration"; done
sqlite3 wg-easy.db "UPDATE user_configs_table SET host='saved.example'; UPDATE general_table SET setup_step=1;"
if /init.sh; then exit 1; fi
test ! -e /tmp/started
sqlite3 wg-easy.db "UPDATE general_table SET setup_step=0;"
/init.sh
grep -Fx saved.example /tmp/started
TEST_IP=192.0.2.21 /init.sh
grep -Fx 192.0.2.21 /tmp/started
test "$(sqlite3 wg-easy.db 'SELECT host FROM user_configs_table')" = 192.0.2.21
sqlite3 wg-easy.db "UPDATE user_configs_table SET host='';"
if /init.sh; then exit 1; fi
WG_HOST=manual.example TEST_IP=192.0.2.22 /init.sh
grep -Fx manual.example /tmp/started
`)
}

func TestWireguardMigratesLegacyClients(t *testing.T) {
	f := newFixture(t, "wireguard", "exec sleep infinity", "WG_HOST=192.0.2.1", "WIREGUARD_PASSWORD=integration-password")
	output := f.mustExec("bash", "-ec", `mkdir -p /tmp/bin /etc/wireguard /opt/antizapret/result
echo 192.0.2.0/24 > /opt/antizapret/result/ips.txt
# Only the database update is under test; the panel itself needs a VPN device.
printf '#!/bin/sh\n' > /tmp/bin/node
chmod +x /tmp/bin/node
export PATH=/tmp/bin:$PATH
cd /etc/wireguard
for migration in /app/server/database/migrations/*.sql; do sqlite3 wg-easy.db < "$migration"; done
# An unreadable file must stay in place for another attempt.
printf '{"server":' > wg0.json
if /init.sh; then exit 1; fi
test -f wg0.json
test ! -e wg0.json.backup
cat > wg0.json <<'JSON'
{"server": {"privateKey": "server-private", "publicKey": "server-public", "address": "10.1.166.1"},
 "clients": {
  "1": {"name": "phone", "address": "10.1.166.2", "privateKey": "private-1", "publicKey": "public-1", "preSharedKey": "shared-1",
        "createdAt": "2025-01-01T00:00:00.000Z", "updatedAt": "2025-01-01T00:00:00.000Z", "expiredAt": null, "enabled": true},
  "2": {"name": "o'laptop", "address": "10.1.166.3", "privateKey": "private-2", "publicKey": "public-2", "preSharedKey": "shared-2",
        "createdAt": "2025-01-01T00:00:00.000Z", "updatedAt": "2025-01-01T00:00:00.000Z", "enabled": false}}}
JSON
cp wg0.json valid.json
for field in '.server.publicKey' '.clients["2"].address' '.clients["1"].privateKey' '.clients["2"].publicKey'; do
    jq "del($field)" valid.json > wg0.json
    if /init.sh; then exit 1; fi
    test -f wg0.json
    test ! -e wg0.json.backup
done
cp valid.json wg0.json
# Force a failure on the second client, then retry with the same file.
sqlite3 wg-easy.db "UPDATE interfaces_table SET private_key='original';
CREATE TRIGGER fail_second BEFORE INSERT ON clients_table WHEN NEW.name != 'phone'
BEGIN SELECT RAISE(ABORT, 'second client'); END;"
if /init.sh; then exit 1; fi
test -f wg0.json
test ! -e wg0.json.backup
test "$(sqlite3 wg-easy.db 'SELECT private_key FROM interfaces_table;')" = original
test "$(sqlite3 wg-easy.db 'SELECT count(*) FROM clients_table;')" = 0
sqlite3 wg-easy.db 'DROP TRIGGER fail_second;'
# Fail the rename after COMMIT and verify the retry only archives the file.
printf '#!/bin/sh\nexit 1\n' > /tmp/bin/mv
chmod +x /tmp/bin/mv
if /init.sh; then exit 1; fi
test -f wg0.json
test "$(sqlite3 wg-easy.db 'SELECT count(*) FROM clients_table;')" = 2
rm /tmp/bin/mv
/init.sh
test -f wg0.json.backup
test ! -e wg0.json
# Existing clients need the current server key, so the file is not applied again.
sed 's/server-private/other-private/' wg0.json.backup > wg0.json
if /init.sh; then exit 1; fi
test -f wg0.json
sqlite3 wg-easy.db "SELECT private_key, public_key FROM interfaces_table; SELECT name, ipv4_address, private_key, pre_shared_key, persistent_keepalive, enabled FROM clients_table ORDER BY id;"`)
	want := "server-private|server-public\nphone|10.1.166.2|private-1|shared-1|0|1\no'laptop|10.1.166.3|private-2|shared-2|0|0\n"
	if !strings.HasSuffix(output, want) {
		t.Fatalf("migrated configuration = %q, want %q", output, want)
	}
}
