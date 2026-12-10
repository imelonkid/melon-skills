import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "ai-video-copilot"
SCRIPTS_DIR = SKILL_DIR / "scripts"


class AiVideoCopilotTests(unittest.TestCase):
    def test_skill_and_docs_exist(self):
        self.assertTrue((SKILL_DIR / "SKILL.md").exists())
        self.assertTrue((ROOT / "site" / "ai-video-copilot.html").exists())
        for name in ("init_project.py", "build_preview.py", "render.py", "quota_guard.py", "prep_video.py", "produce.py"):
            script = SCRIPTS_DIR / name
            self.assertTrue(script.exists(), f"missing script: {name}")
            res = subprocess.run([sys.executable, "-m", "py_compile", str(script)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_render_enforces_yuv420p_and_faststart(self):
        content = (SCRIPTS_DIR / "render.py").read_text(encoding="utf-8")
        self.assertIn('"-pix_fmt", "yuv420p"', content)
        self.assertIn('"-movflags", "+faststart"', content)

    def test_init_preview_and_quota_guard_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "demo-film"
            res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "init_project.py"),
                    "--dir", str(proj),
                    "--name", "DEMO_FILM",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("DEMO_FILM", res.stdout)
            self.assertTrue((proj / "storyboard.json").exists())
            self.assertTrue((proj / "budget.json").exists())
            self.assertTrue((proj / "assets" / "refs").is_dir())
            self.assertTrue((proj / "assets" / "images").is_dir())
            self.assertTrue((proj / "assets" / "videos").is_dir())
            self.assertTrue((proj / "assets" / "audio").is_dir())
            self.assertTrue((proj / "output").is_dir())

            # Preview generation should succeed on freshly initialized project
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "build_preview.py"), "--project-dir", str(proj)],
                capture_output=True,
                text=True,
                check=True,
            )
            preview_html = (proj / "preview.html").read_text(encoding="utf-8")
            self.assertIn("DEMO_FILM", preview_html)
            self.assertIn("copyPrompt", preview_html)

            # Quota guard: pass within $40 limit, abort over $40 limit
            pass_res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "quota_guard.py"),
                    "--project-dir", str(proj),
                    "check",
                    "--account", "google_monthly_usd",
                    "--estimated", "10.0",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(pass_res.returncode, 0, pass_res.stderr)

            abort_res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "quota_guard.py"),
                    "--project-dir", str(proj),
                    "check",
                    "--account", "google_monthly_usd",
                    "--estimated", "45.0",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(abort_res.returncode, 2)

            # Record & sync
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "quota_guard.py"),
                    "--project-dir", str(proj),
                    "record",
                    "--account", "google_ultra_credits",
                    "--cost", "45",
                    "--note", "test run",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            budget = json.loads((proj / "budget.json").read_text(encoding="utf-8"))
            ultra = next(a for a in budget["accounts"] if a["id"] == "google_ultra_credits")
            self.assertEqual(ultra["spent_in_project"], 45.0)

    def test_prep_video_and_produce_helpers(self):
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            import prep_video
            import produce
        finally:
            sys.path.pop(0)

        cmd_strip = prep_video.build_ffmpeg_cmd(
            Path("in.mp4"), Path("out.mp4"), 0.0, 10.0, 24, "1280x720", strip_audio=True
        )
        self.assertIn("-an", cmd_strip)
        self.assertIn("yuv420p", cmd_strip)

        cmd_keep = prep_video.build_ffmpeg_cmd(
            Path("in.mp4"), Path("out.mp4"), 0.0, 10.0, 24, "1280x720", strip_audio=False
        )
        self.assertNotIn("-an", cmd_keep)
        self.assertIn("aac", cmd_keep)

        # sanitize_error must redact API keys, tokens, query params, and oversized HTML
        fake_key = "AIza" + "X" * 30
        fake_aq = "AQ." + "Y" * 24
        raw = f"Error calling https://example.com/v1?key={fake_key} with {fake_aq} and Bearer abc.def"
        cleaned = produce.sanitize_error(raw, env_key=fake_key)
        self.assertNotIn(fake_key, cleaned)
        self.assertNotIn(fake_aq, cleaned)
        self.assertIn("[REDACTED", cleaned)

        html_err = "<!DOCTYPE html><html><head><title>502 Bad Gateway</title></head><body>" + "x" * 1000 + "</body></html>"
        self.assertEqual(produce.sanitize_error(html_err), "HTTP Error Response: 502 Bad Gateway")

        # build_cli_command builds expected gemini-api invocation
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            cmd, out_path = produce.build_cli_command(
                {
                    "type": "video",
                    "prompt": "Slow dolly in",
                    "output": "assets/videos/shot_01.mp4",
                    "inputs": ["assets/refs/hero.png"],
                    "resolution": "360p",
                },
                proj,
                dry_run=True,
            )
            self.assertEqual(out_path, proj / "assets/videos/shot_01.mp4")
            self.assertIn("gemini-omni-1.2-flash", cmd)
            self.assertIn("360p", cmd)
            self.assertIn("--dry-run", cmd)


if __name__ == "__main__":
    unittest.main()
