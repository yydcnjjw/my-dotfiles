import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONFIGURATOR = ROOT / "dot_local" / "libexec" / "executable_configure-systemd-resolved"


class SystemdResolvedConfigurationRenderTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        temporary_root = Path(self.temporary_directory.name)
        self.system_root = temporary_root / "system-root"
        self.render_root = temporary_root / "rendered"

        (self.system_root / "etc/docker").mkdir(parents=True)
        (self.system_root / "etc/docker/daemon.json").write_text(
            json.dumps(
                {
                    "registry-mirrors": ["https://mirror.example.test"],
                    "ipv6": True,
                    "dns": ["192.0.2.53"],
                    "proxies": {"no-proxy": "*.example.test"},
                }
            ),
            encoding="utf-8",
        )
        (self.system_root / "etc/hosts").write_text(
            "# hosts\n"
            "127.0.0.1 localhost\n"
            "192.0.2.115 yydcnjjw.com alias.example # proxy\n"
            "192.0.2.20 unrelated.example\n",
            encoding="utf-8",
        )
        (self.system_root / "etc/nsswitch.conf").write_text(
            "passwd: files systemd\n"
            "hosts: mymachines resolve [!UNAVAIL=return] files myhostname dns\n"
            "services: files\n",
            encoding="utf-8",
        )

    def render(self, static_ip="192.0.2.115", gateway="172.17.0.1"):
        return subprocess.run(
            [
                "bash",
                str(CONFIGURATOR),
                "--static-ip",
                static_ip,
                "--gateway",
                gateway,
                "--system-root",
                str(self.system_root),
                "--render-only",
                str(self.render_root),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_renders_native_static_record_and_resolved_policy(self):
        result = self.render()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads((self.render_root / "static-record.rr").read_text()),
            {
                "key": {"name": "yydcnjjw.com", "type": 1},
                "address": "192.0.2.115",
            },
        )
        resolved_config = (self.render_root / "resolved.conf").read_text()
        self.assertIn("DNSStubListenerExtra=172.17.0.1", resolved_config)
        self.assertIn("FallbackDNS=\n", resolved_config)
        self.assertIn("LLMNR=no", resolved_config)
        self.assertIn("MulticastDNS=no", resolved_config)
        self.assertIn("ReadEtcHosts=no", resolved_config)
        self.assertIn("ReadStaticRecords=yes", resolved_config)

    def test_structurally_replaces_only_docker_dns(self):
        result = self.render()

        self.assertEqual(result.returncode, 0, result.stderr)
        daemon_config = json.loads((self.render_root / "daemon.json").read_text())
        self.assertEqual(daemon_config["dns"], ["172.17.0.1"])
        self.assertEqual(daemon_config["registry-mirrors"], ["https://mirror.example.test"])
        self.assertTrue(daemon_config["ipv6"])
        self.assertEqual(daemon_config["proxies"], {"no-proxy": "*.example.test"})

    def test_removes_only_the_published_hostname_from_hosts(self):
        result = self.render()

        self.assertEqual(result.returncode, 0, result.stderr)
        hosts = (self.render_root / "hosts").read_text()
        self.assertNotIn("yydcnjjw.com", hosts)
        self.assertIn("192.0.2.115 alias.example # proxy", hosts)
        self.assertIn("192.0.2.20 unrelated.example", hosts)

    def test_nss_checks_local_files_before_resolved(self):
        result = self.render()

        self.assertEqual(result.returncode, 0, result.stderr)
        nsswitch = (self.render_root / "nsswitch.conf").read_text()
        self.assertIn(
            "hosts: files mymachines resolve [!UNAVAIL=return] myhostname dns",
            nsswitch,
        )
        self.assertEqual(sum(line.startswith("hosts:") for line in nsswitch.splitlines()), 1)

    def test_docker_restart_recovers_the_extra_resolved_listener(self):
        result = self.render()

        self.assertEqual(result.returncode, 0, result.stderr)
        unit_drop_in = (self.render_root / "docker-resolved.conf").read_text()
        self.assertIn("Wants=systemd-resolved.service", unit_drop_in)
        self.assertIn("After=systemd-resolved.service", unit_drop_in)
        self.assertIn(
            "ExecStartPost=/usr/bin/systemctl --no-block try-restart systemd-resolved.service",
            unit_drop_in,
        )

    def test_rejects_invalid_static_ipv4(self):
        result = self.render(static_ip="not-an-ip")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid static IPv4 address", result.stderr)


class SystemdResolvedActivationWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.script = CONFIGURATOR.read_text(encoding="utf-8")

    def test_networkmanager_dns_switch_does_not_restart_networkmanager(self):
        self.assertNotIn(
            "systemctl restart NetworkManager.service",
            self.script,
            "restarting NetworkManager can leave Wi-Fi disconnected during activation",
        )
        self.assertNotIn("nmcli general reload conf dns-full dns-rc", self.script)
        self.assertIn("nmcli general reload conf,dns-full,dns-rc", self.script)

    def test_rollback_tracks_resolved_socket_activation(self):
        for unit in (
            "systemd-resolved.service",
            "systemd-resolved-varlink.socket",
            "systemd-resolved-monitor.socket",
        ):
            self.assertIn(unit, self.script)
        self.assertIn("resolved_units", self.script)
        self.assertIn('sudo systemctl stop "${resolved_units[@]}"', self.script)


if __name__ == "__main__":
    unittest.main()
