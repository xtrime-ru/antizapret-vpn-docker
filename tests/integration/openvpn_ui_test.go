package integration

import (
	"testing"

	"github.com/moby/moby/api/types/container"
	"github.com/moby/moby/api/types/mount"
	"github.com/moby/moby/client"
)

func TestOpenVPNUIStartupAndLocalHealth(t *testing.T) {
	volume := fixtureWithHost(t, "openvpn-ui", "exec sleep infinity", &container.HostConfig{
		Mounts: []mount.Mount{{Type: mount.TypeVolume, Target: "/opt/openvpn-ui/db"}},
	})
	volume.mustExec("sh", "-ec", `
if OPENVPN_EXTERNAL_IP=192.0.2.10 OPENVPN_ADMIN_PASSWORD= /opt/start.sh 2>/tmp/setup-error; then exit 1; fi
grep -q OPENVPN_ADMIN_PASSWORD /tmp/setup-error`)
	start := func(password string) *fixture {
		f := fixtureWithHost(t, "openvpn-ui", "", &container.HostConfig{VolumesFrom: []string{volume.id}},
			"OPENVPN_EXTERNAL_IP=192.0.2.10", "DOCKER_SUBNET=10.200.0.0/24",
			"OPENVPN_ADMIN_PASSWORD="+password, "OPENVPN_ADMIN_USERNAME=admin")
		f.runtime()
		f.mustExec("/opt/healthcheck.sh", "--ready")
		f.mustExec("sqlite3", "/opt/openvpn-ui/db/data.db", "PRAGMA integrity_check;")
		f.mustExec("docktinel", "healthcheck")
		return f
	}
	stop := func(f *fixture) {
		if _, err := f.cli.ContainerStop(t.Context(), f.id, client.ContainerStopOptions{}); err != nil {
			t.Fatal(err)
		}
	}
	first := start("integration-first")
	first.mustExec("sqlite3", "/opt/openvpn-ui/db/data.db", "INSERT INTO user(login,name,email,created,updated) VALUES('other','Other','other@example.com',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP);")
	stop(first)
	second := start("integration-second")
	second.mustExec("sh", "-ec", `
test "$(sqlite3 /opt/openvpn-ui/db/data.db 'SELECT count(*) FROM user')" = 2
login() { curl -sS -o /dev/null -w '%{http_code}' -d "login=admin&password=$1" http://127.0.0.1:8080/login; }
test "$(login integration-first)" = 200
test "$(login integration-second)" = 303
`)
	stop(second)
	saved := start("")
	saved.mustExec("sh", "-ec", `test "$(curl -sS -o /dev/null -w '%{http_code}' -d 'login=admin&password=integration-second' http://127.0.0.1:8080/login)" = 303`)
}
