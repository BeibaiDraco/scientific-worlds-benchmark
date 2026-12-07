"""Exercise the public CLI routes and reject unverified native evidence."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from antigravity import parse_stream
from codex_cli import collect


class Harnesses(unittest.TestCase):
    def test_native_and_custom_probe_entry_points(self):
        fixtures = ROOT / "tests/fixtures"
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "PATH": str(fixtures) + os.pathsep + os.environ["PATH"], "CODEX_HOME": tmp,
                   "SW_API_KEY": "private-fixture-value"}
            for route in ("codex", "gemini", "command"):
                with self.subTest(route=route):
                    directory = Path(tmp) / route
                    argv = [sys.executable, str(ROOT / "host/run.py"), "probe", str(directory),
                            "--provider", route, "--model", "fixture-model"]
                    if route == "command":
                        argv.extend(["--adapter", str(fixtures / "harness")])
                    subprocess.run(argv, check=True, capture_output=True, timeout=15, env=env)
                    result = json.loads((directory / "result.json").read_bytes())
                    self.assertTrue(result["passed"])
                    self.assertFalse(result["formal_score_eligible"])
                    self.assertEqual(result["generated_tokens"], 13)
                    for file in directory.rglob("*"):
                        if file.is_file():
                            self.assertNotIn(b"private-fixture", file.read_bytes())

    def test_command_rejects_unknown_usage_and_wrong_identity(self):
        from harness_io import CommandClient
        import time
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "adapter"
            for idx, response in enumerate([{"model": "other", "text": "FINISH", "output_tokens": 2},
                                            {"model": "mine", "text": "FINISH", "output_tokens": None}]):
                script.write_text("#!/usr/bin/env python3\nprint(" + repr(json.dumps(response)) + ")\n")
                script.chmod(0o700)
                client = CommandClient("mine", script)
                with self.assertRaises(ValueError):
                    client.completion("prompt", 100, time.monotonic() + 5, root / str(idx))

    def test_gemini_rejects_missing_policy_and_inconsistent_usage(self):
        start = {"event": "init", "conversation_id": "s", "init": {"agent": "scientific-console", "model": "m"}}
        usage = {"input_tokens": 1, "output_tokens": 7, "thinking_tokens": 3, "total_tokens": 8}
        step = {"event": "step_update", "step_update": {"conversation_id": "s", "step_type": "agent_response",
                                                        "state": "DONE", "usage": {"output_tokens": 7}}}
        final = {"event": "result", "result": {"conversation_id": "s", "num_turns": 1, "status": "SUCCESS",
                                               "response": "FINISH", "usage": usage}}
        events = [start, step, final]
        hooks = [{"session": "s", "event": "SessionStart"}]
        self.assertEqual(parse_stream(events, hooks, "m"), ("FINISH", 7))
        with self.assertRaises(ValueError):
            parse_stream(events, [], "m")
        step["step_update"]["usage"]["output_tokens"] = 5
        with self.assertRaises(ValueError):
            parse_stream(events, hooks, "m")

    def test_codex_rejects_native_actions_and_wrong_thread(self):
        for scope, kind in [("mine", "commandExecution"), ("different", "agentMessage")]:
            rpc = Mock()
            rpc.read.return_value = {"method": "item/started", "params": {"threadId": scope, "turnId": "t",
                                                                          "item": {"id": "i", "type": kind}}}
            with self.assertRaises(ValueError):
                collect(rpc, "mine", io.StringIO())
