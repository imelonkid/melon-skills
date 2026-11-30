"""Desktop probes, signing material verification, and Apple secret sync tests."""
import base64
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/macos-desktop-launch/scripts"
script = SCRIPTS / "verify.py"
spec = importlib.util.spec_from_file_location("desktop_verify", script)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class DesktopProbeTest(unittest.TestCase):
    def setUp(self):
        self.target = SimpleNamespace(write_test=True, bucket="example-bucket",
                                      endpoint="oss-cn-beijing.aliyuncs.com",
                                      prefix="sample/desktop", read_base="https://cdn.example.com/files")
        self.upload = MagicMock()
        self.download = MagicMock()
        self.upload.getresponse.return_value.status = 200
        self.download.getresponse.return_value.status = 200
        self.download.getresponse.return_value.read.side_effect = (
            lambda size: self.upload.request.call_args.args[2])
        for mock in (patch.object(verify.sys.stdin, "isatty", return_value=True),
                     patch.object(verify.getpass, "getpass", return_value="fixture")):
            mock.start()
            self.addCleanup(mock.stop)
        connections = patch.object(verify.http.client, "HTTPSConnection", side_effect=[self.upload, self.download])
        self.connect = connections.start()
        self.addCleanup(connections.stop)

    def test_download_is_anonymous_at_player_url(self):
        verify.oss(self.target)
        self.assertEqual(self.upload.request.call_args.args[:2], ("PUT", "/sample/desktop/ci-test.txt"))
        self.assertEqual(self.connect.call_args_list[-1].args, ("cdn.example.com",))
        self.download.request.assert_called_once_with("GET", "/files/ci-test.txt", None, {})

    def test_stale_read_is_rejected(self):
        self.download.getresponse.return_value.read.side_effect = lambda size: b"old"
        with self.assertRaisesRegex(ValueError, "读回内容"):
            verify.oss(self.target)

    def test_failed_write_does_not_read_existing_object(self):
        self.upload.getresponse.return_value.status = 403
        with self.assertRaisesRegex(ValueError, "PUT"):
            verify.oss(self.target)
        self.download.request.assert_not_called()

    def test_registration_reads_modular_config_d_and_legacy_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            portal = Path(tmp) / "portal"
            sdir = portal / "config.d/services"
            sdir.mkdir(parents=True)
            (sdir / "sample.json").write_text(json.dumps({
                "name": "sample",
                "repo": "imelonkid/sample",
                "ends": [{
                    "end": "desktop",
                    "prefix": "v",
                    "release": "release-desktop.yml",
                    "online": {"url": "https://example.com/sample/desktop/latest.json"},
                }],
            }), encoding="utf-8")
            for cfg_arg in (portal / "config.d", sdir, portal / "config.json"):
                verify.registration(SimpleNamespace(
                    config=str(cfg_arg),
                    repo="imelonkid/sample",
                    tag_prefix="v",
                    workflow="release-desktop.yml",
                    manifest="https://example.com/sample/desktop/latest.json",
                ))


class AppleMaterialsAndSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="shed-apple-test-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.p12 = self.tmp / "developer-id.p12"
        self.p8 = self.tmp / "AuthKey_FIXTURE.p8"
        self.password = "fixture-p12-pass-001"
        self.key_id = "FIXKEY1234"
        self.issuer_id = "11111111-2222-3333-4444-555555555555"

        key_pem = self.tmp / "signing.key"
        cert_pem = self.tmp / "signing.crt"
        openssl = shutil.which("openssl") or "/usr/bin/openssl"
        subprocess.run(
            [openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
             "-keyout", str(key_pem), "-out", str(cert_pem), "-days", "2",
             "-subj", "/CN=Developer ID Application: Fixture (TEST123456)"],
            check=True, capture_output=True,
        )
        # Export using legacy RC2-40-CBC (same cipher macOS Keychain uses) when supported.
        help_out = subprocess.run([openssl, "pkcs12", "-help"], capture_output=True, text=True).stderr
        export_cmd = [openssl, "pkcs12", "-export", "-inkey", str(key_pem), "-in", str(cert_pem),
                      "-out", str(self.p12), "-passout", f"pass:{self.password}"]
        if "-legacy" in help_out:
            export_cmd.insert(2, "-legacy")
        subprocess.run(export_cmd, check=True, capture_output=True)

        subprocess.run(
            [openssl, "genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256",
             "-out", str(self.p8)],
            check=True, capture_output=True,
        )

        self.apple_env = self.tmp / "apple.zsh"
        self.apple_env.write_text(
            f'export MAC_CERT_P12="{self.p12}"\n'
            f'export MAC_CERT_P8="{self.p8}"\n'
            f'export MAC_CERT_P12_PASSWORD="{self.password}"\n'
            f'export NOTARY_KEY_ID="{self.key_id}"\n'
            f'export NOTARY_ISSUER_ID="{self.issuer_id}"\n',
            encoding="utf-8",
        )

    def _clean_env(self, path_override=None):
        env = {k: v for k, v in os.environ.items()
               if k not in {"MAC_CERT_P12", "MAC_CERT_P8", "MAC_CERT_P12_PASSWORD",
                            "NOTARY_KEY_ID", "NOTARY_ISSUER_ID", "MAC_CERT_BASE_PATH"}}
        env["APPLE_ENV_FILE"] = str(self.apple_env)
        if path_override is not None:
            env["PATH"] = path_override
        return env

    def test_verify_materials_passes_on_default_openssl(self):
        res = subprocess.run(
            ["bash", str(SCRIPTS / "verify-materials.sh")],
            env=self._clean_env(), capture_output=True, text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("通过：Developer ID Application 证书有效", res.stdout)

    @unittest.skipUnless(Path("/usr/bin/openssl").exists(), "requires macOS system /usr/bin/openssl")
    def test_verify_materials_passes_on_system_libressl(self):
        res = subprocess.run(
            ["bash", str(SCRIPTS / "verify-materials.sh")],
            env=self._clean_env(path_override="/usr/bin:/bin"),
            capture_output=True, text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("通过：Developer ID Application 证书有效", res.stdout)

    def test_sync_apple_secrets_dry_run_and_apply(self):
        fake_bin = self.tmp / "bin"
        fake_bin.mkdir()
        record_file = self.tmp / "gh-calls.jsonl"
        fake_gh = fake_bin / "gh"
        fake_gh.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "data = {'args': sys.argv[1:], 'stdin': sys.stdin.read()}\n"
            "with open(os.environ['GH_RECORD'], 'a', encoding='utf-8') as f:\n"
            "    f.write(json.dumps(data) + '\\n')\n",
            encoding="utf-8",
        )
        fake_gh.chmod(0o755)

        env = self._clean_env(path_override=f"{fake_bin}:{os.environ.get('PATH', '/usr/bin:/bin')}")
        env["GH_RECORD"] = str(record_file)

        # Default dry-run must verify without calling gh or leaking secret values.
        dry = subprocess.run(
            ["bash", str(SCRIPTS / "sync-apple-secrets.sh"), "--repo", "imelonkid/sample"],
            env=env, capture_output=True, text=True,
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertFalse(record_file.exists())
        for secret_val in (self.password, self.key_id, self.issuer_id):
            self.assertNotIn(secret_val, dry.stdout + dry.stderr)

        # Explicit --apply writes all 5 secrets via stdin to production.
        applied = subprocess.run(
            ["bash", str(SCRIPTS / "sync-apple-secrets.sh"), "--repo", "imelonkid/sample", "--apply"],
            env=env, capture_output=True, text=True,
        )
        self.assertEqual(applied.returncode, 0, applied.stderr)
        calls = [json.loads(line) for line in record_file.read_text(encoding="utf-8").splitlines()]
        by_name = {c["args"][2]: c for c in calls}
        self.assertEqual(set(by_name), {
            "MACOS_CERT_P12_BASE64",
            "MACOS_CERT_P12_PASSWORD",
            "NOTARY_KEY_P8_BASE64",
            "NOTARY_KEY_ID",
            "NOTARY_ISSUER_ID",
        })
        for name, call in by_name.items():
            self.assertEqual(call["args"], ["secret", "set", name, "--env", "production", "-R", "imelonkid/sample"])
        self.assertEqual(base64.b64decode(by_name["MACOS_CERT_P12_BASE64"]["stdin"]), self.p12.read_bytes())
        self.assertEqual(by_name["MACOS_CERT_P12_PASSWORD"]["stdin"], self.password)
        self.assertEqual(base64.b64decode(by_name["NOTARY_KEY_P8_BASE64"]["stdin"]), self.p8.read_bytes())
        self.assertEqual(by_name["NOTARY_KEY_ID"]["stdin"], self.key_id)
        self.assertEqual(by_name["NOTARY_ISSUER_ID"]["stdin"], self.issuer_id)


if __name__ == "__main__":
    unittest.main()
