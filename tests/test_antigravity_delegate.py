"""Run against a disposable CLI. No external model, account or project is needed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/antigravity-delegate/scripts/delegate.py"

FAKE = """
import json, os, sys
from pathlib import Path

def event(name, **data):
    print(json.dumps(dict(event=name, **data)), flush=True)

def flag(name):
    return sys.argv[sys.argv.index(name)+1]

case = os.environ['FAKE_CASE']
assert '--dangerously-skip-permissions' not in sys.argv and '--continue' not in sys.argv
assert flag('--output-format') == 'stream-json' and flag('--print-timeout') == '30s'
assert flag('--mode') == ('accept-edits' if case == 'edit' else 'plan')
assert '$(touch unexpected)' in flag('-p')
if case == 'edit':
    assert 'src/main.py' in flag('-p')
if case == 'follow':
    assert flag('--conversation') == 'turn1'
if case == 'lost':
    event('result',result=dict(status='ERROR',conversation_id='turn1',
          error='conversation "turn1" not found',response='hidden_payload'))
    sys.exit(1)
print('startup noise', file=sys.stderr)
cwd = Path.cwd() if case != 'wrong_dir' else Path.cwd().parent
event('init', conversation_id='turn1', init={'cwd':str(cwd)})
if case in ('selected', 'conflict'):
    line = '] Propagating selected model override to backend: label="Gemini Test (Low)"'
    other = line.replace('Low','High') if case == 'conflict' else line
    Path(flag('--log-file')).write_text('hidden_payload' + chr(10) + line + chr(10) + other)
if case == 'history':
    Path(flag('--log-file')).write_text('Failed to save message for hidden_payload: operation not permitted')
source = Path('install.sh' if case == 'wrong_file' else 'README.md')
content = source.read_text()
params = {'parameters':{'Path':str(cwd / source)}, 'output':'hidden_payload'}
if case == 'no_path':
    params['parameters'].clear()
if case == 'tool_error':
    params['error'] = 'hidden_payload'
if case == 'late':
    event('result',result=dict(conversation_id='turn1',status='SUCCESS',response='premature'))
if case == 'stderr':
    sys.stdout, sys.stderr = sys.stderr, sys.stdout
if case != 'skipped':
    for state in ('ACTIVE', 'ERROR' if case == 'error' else 'DONE'):
        event('step_update',conversation_id='other' if case == 'mixed' else 'turn1',
              step_update=dict(conversation_id='turn1',step_type='tool',
              state=state,tool_name='read_file',tool_info=params,step_index=2))
if case == 'stderr':
    sys.stdout, sys.stderr = sys.stderr, sys.stdout
if case == 'missing':
    sys.exit(0)
if case == 'malformed':
    print('{"event":')
result = dict(conversation_id='other' if case == 'crossed' else 'turn1',
              response=' ' if case == 'empty' else content,
              status='ERROR' if case == 'failed' else 'SUCCESS')
if case == 'usage':
    result['usage'] = dict(input_tokens=8, output_tokens=0, total_tokens=8, extra='hidden_payload',
                           thinking_tokens=False, cache_read_tokens=-1)
if case == 'denied':
    result['denied_actions'] = [{'action':'command','display_name':'hidden_payload'}]
event('result',result=result)
sys.exit(7 if case == 'exit' else 0)
"""


class DelegateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        (self.cwd / "README.md").write_text("测试手册第七节")
        (self.cwd / "install.sh").write_text("其他文件")
        cli = self.cwd / "agy"
        cli.write_text("#!/usr/bin/env python3\n" + textwrap.dedent(FAKE))
        cli.chmod(0o700)

    def launch(self, case, *options):
        cmd = [sys.executable, str(SCRIPT), "--cwd", str(self.cwd), "--timeout", "30", *options]
        p = subprocess.run(cmd, cwd=self.cwd, input="请只读 $(touch unexpected)",
                           env=dict(os.environ, PATH=str(self.cwd) + os.pathsep + os.environ["PATH"],
                                    FAKE_CASE=case), capture_output=True, text=True, timeout=8)
        self.assertFalse((self.cwd / "unexpected").exists())
        self.assertNotIn("hidden_payload", p.stdout + p.stderr)
        return p.returncode, [json.loads(line) for line in p.stdout.splitlines()]

    def test_read_only_stream(self):
        code, events = self.launch("read", "--require-read", "README.md")
        self.assertEqual(code, 0, events)
        self.assertEqual([e["event"] for e in events], ["init", "step_update", "step_update", "result"])
        self.assertEqual(events[2]["file"], "README.md")
        self.assertEqual(events[-1]["tools"], ["read_file"])
        self.assertEqual(events[-1]["outcome"], "待复核")

    def test_usage(self):
        self.assertEqual(self.launch("usage")[1][-1]["usage"],
                         dict(input_tokens=8, output_tokens=0, total_tokens=8))
        self.assertNotIn("usage", self.launch("read")[1][-1])

    def test_model_selection(self):
        self.assertEqual(self.launch("selected")[1][-1]["selected_model"], "Gemini Test (Low)")
        for case in ("conflict", "read"):
            self.assertNotIn("selected_model", self.launch(case)[1][-1])

    def test_only_matching_reads_count(self):
        for case in ("no_path", "wrong_file", "mixed", "late", "stderr", "tool_error"):
            with self.subTest(case=case):
                code, events = self.launch(case, "--require-read", "README.md")
                self.assertEqual(code, 1, events)
                self.assertTrue(events[-1]["problems"])
        code, events = self.launch("read", "--require-read", "README.md", "--require-read", "install.sh")
        self.assertEqual(code, 1)
        self.assertIn("install.sh", str(events[-1]["problems"]))

    def test_explicit_edit_and_follow_up(self):
        for case, opt in [("edit", ["--edit", "src/main.py"]), ("follow", ["--conversation", "turn1"])]:
            with self.subTest(case=case):
                code, events = self.launch(case, *opt)
                self.assertEqual(code, 0, events)
                self.assertEqual(events[-1]["conversation_id"], "turn1")

    def test_cli_success_is_insufficient(self):
        for case in ("denied", "empty", "missing", "crossed", "wrong_dir", "failed",
                     "error", "exit", "malformed", "skipped"):
            with self.subTest(case=case):
                code, events = self.launch(case, "--require-tool", "read_file")
                self.assertNotEqual(code, 0)
                self.assertTrue(events[-1]["problems"])
                self.assertEqual(events[-1]["outcome"], "未完成")

    def test_missing_conversation_before_init(self):
        code, events = self.launch("lost", "--conversation", "turn1")
        self.assertEqual(code, 1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["status"], "ERROR")
        self.assertIn("找不到指定的历史会话", str(events[0]["problems"]))
        self.assertEqual(events[0]["response"], "")

    def test_history_warning_does_not_lose_reply(self):
        code, events = self.launch("history")
        self.assertEqual(code, 0)
        self.assertTrue(events[-1]["warnings"])
        self.assertEqual(events[-1]["response"], "测试手册第七节")

    def test_scope_and_project_mismatch(self):
        (self.cwd / "outside").symlink_to(self.cwd.parent)
        for path in (".", "../other", "/other", "outside/file"):
            with self.subTest(path=path):
                self.assertEqual(self.launch("edit", "--edit", path), (2, []))
        code, events = self.launch("read", "--conversation", "different")
        self.assertNotEqual(code, 0)
        self.assertTrue(events[-1]["problems"])


if __name__ == "__main__":
    unittest.main()
