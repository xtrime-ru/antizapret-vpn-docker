package integration

import (
	"context"
	"strings"
	"testing"

	"github.com/moby/moby/api/types/container"
	"github.com/moby/moby/api/types/mount"
	"github.com/moby/moby/client"
)

func TestOpenVPNManagementSocketSurvivesRestart(t *testing.T) {
	requireService(t, "openvpn")
	ui := fixtureWithHost(t, "openvpn-ui", "", &container.HostConfig{
		Mounts: []mount.Mount{{Type: mount.TypeVolume, Target: "/etc/openvpn"}},
	}, "OPENVPN_ADMIN_PASSWORD=integration-only", "OPENVPN_EXTERNAL_IP=192.0.2.10")
	ui.runtime()
	ui.mustExec("grep", "-Fx", "management /etc/openvpn/run/management.sock unix", "/opt/openvpn-ui/conf/openvpn-server-config.tpl")

	// Exercise the real daemon and UI on an isolated volume. No tunnel or host networking.
	server := fixtureWithHost(t, "openvpn", `
cd /etc/openvpn
mkdir -p /dev/net
ln -sf /dev/null /dev/net/tun
if [ ! -f pki/test.key ]; then
    mkdir -p pki /opt/antizapret/result
    touch pki/vars /opt/antizapret/result/openvpn-blocked-ranges.txt
    echo fixture > pki/crl.pem
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 1 -subj /CN=test -keyout pki/test.key -out pki/ca.crt
    printf '#!/bin/sh\nexit 0\n' > /opt/app/update-crl.sh
    : > /opt/app/fw-rules.sh
    cat > server.conf <<'EOF'
management 0.0.0.0 2080
dev null
local 127.0.0.1
tls-server
dh none
ca pki/ca.crt
cert pki/ca.crt
key pki/test.key
user nobody
group nogroup
EOF
fi
exec /opt/app/docker-entrypoint.sh`, &container.HostConfig{VolumesFrom: []string{ui.id}, NetworkMode: "none"})

	version := strings.Fields(server.mustExec("openvpn", "--version"))[1]
	check := func() {
		eventually(t, func(ctx context.Context) (string, error) {
			out, _, err := ui.exec(ctx, "sh", "-ec", `
cd /etc/openvpn
test "$(stat -c %a run)" = 700
test -S run/management.sock
curl -fsS -c /tmp/cookies -d 'login=admin&password=integration-only' http://127.0.0.1:8080/login >/dev/null
curl -fsS -b /tmp/cookies http://127.0.0.1:8080/ | grep 'info-box-number3'`)
			return out, err
		}, func(out string) bool { return strings.Contains(out, version) })
		server.mustExec("sh", "-ec", `! grep -qi ':0820 .* 0A ' /proc/net/tcp /proc/net/tcp6`)
	}
	check()
	if _, err := server.cli.ContainerKill(t.Context(), server.id, client.ContainerKillOptions{Signal: "SIGKILL"}); err != nil {
		t.Fatal(err)
	}
	server.waitExit()
	ui.mustExec("test", "-S", "/etc/openvpn/run/management.sock")
	if _, err := server.cli.ContainerStart(t.Context(), server.id, client.ContainerStartOptions{}); err != nil {
		t.Fatal(err)
	}
	check()
	if _, err := ui.cli.ContainerRestart(t.Context(), ui.id, client.ContainerRestartOptions{}); err != nil {
		t.Fatal(err)
	}
	ui.runtime()
	check()
}
