import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from claude_code import ClaudeCode, parse_stream


MODEL = "fixture-claude"
FIXTURE_PATH = str(ROOT / "tests/fixtures") + os.pathsep + os.environ["PATH"]


class ClaudeCodeTransport(unittest.TestCase):
    def setUp(self):
        self.assertTrue(os.access(ROOT / "tests/fixtures/claude", os.X_OK), "Claude Code fixture must be executable")

    def test_cli_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "probe"
            env = dict(os.environ, PATH=FIXTURE_PATH, ANTHROPIC_API_KEY="fixture-secret",
                       ANTHROPIC_AUTH_TOKEN="fixture-secret", CLAUDE_CODE_OAUTH_TOKEN="fixture-secret",
                       SW_API_KEY="fixture-secret")
            probe = subprocess.run([sys.executable, "host/run.py", "claude-probe", str(run), "--model", MODEL],
                                   env=env, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(probe.returncode, 0, probe.stderr)
            result = json.loads(probe.stdout)
            self.assertTrue(result["passed"])
            self.assertEqual(result["generated_tokens"], 13)
            self.assertFalse(result["formal_score_eligible"])
            self.assertIn("zero model calls", result["claude_code_version"])
            self.assertTrue((run / "claude/events.jsonl").is_file())
            for record in run.rglob("*"):
                if record.is_file():
                    self.assertNotIn("fixture-account-details", record.read_text())
                    self.assertNotIn("fixture-secret", record.read_text())

    def test_timeout_preserves_unfinished_transcript(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"PATH": FIXTURE_PATH}):
            evidence = Path(tmp) / "turn"
            with self.assertRaisesRegex(TimeoutError, "Usage is unknown"):
                ClaudeCode(MODEL, "low").completion("FIXTURE_TIMEOUT", 64, time.monotonic() + 1, evidence)
            self.assertIn("init", (evidence / "events.jsonl").read_text())
            self.assertIn("paused", (evidence / "stderr.txt").read_text())

    def test_rejects_model_tools_usage_and_overage(self):
        def stream():
            return [
                {"type": "system", "subtype": "init", "model": MODEL, "tools": [], "mcp_servers": [],
                 "apiKeySource": "none", "session_id": "session"},
                {"type": "assistant", "session_id": "session", "message": {
                    "model": MODEL, "content": [{"type": "text", "text": "FINISH"}]}},
                {"type": "result", "subtype": "success", "session_id": "session", "is_error": False,
                 "result": "FINISH", "usage": {"output_tokens": 7}, "modelUsage": {MODEL: {"outputTokens": 7}}},
            ]

        self.assertEqual(parse_stream(stream(), MODEL, 0), ("FINISH", 7))
        for key, value in {"model": "alias", "tools": ["Read"], "apiKeySource": "key", "mcp_servers": ["mcp"]}.items():
            with self.subTest(key=key):
                events = stream()
                events[0][key] = value
                with self.assertRaises(ValueError):
                    parse_stream(events, MODEL, 0)
        events = stream()
        events[1]["message"]["content"].append({"type": "server_tool_use"})
        with self.assertRaisesRegex(ValueError, "tool call"):
            parse_stream(events, MODEL, 0)
        events = stream()
        events[2]["modelUsage"][MODEL]["outputTokens"] = 8
        with self.assertRaisesRegex(ValueError, "token totals"):
            parse_stream(events, MODEL, 0)
        events = stream()
        events.insert(1, {"type": "rate_limit_event", "rate_limit_info": {"isUsingOverage": True}})
        with self.assertRaisesRegex(ValueError, "overage"):
            parse_stream(events, MODEL, 0)
        with self.assertRaisesRegex(ValueError, "exit 1"):
            parse_stream(stream(), MODEL, 1)


if __name__ == "__main__":
    unittest.main()
