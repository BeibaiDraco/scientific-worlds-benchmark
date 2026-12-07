"""Gemini through Google's signed-in Antigravity CLI (agy)."""
from collections import Counter
import json
import math
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

from harness_io import environment, executable, invoke, left

AGENT = """---
name: scientific-console
description: A participant using the Virtual Brain console.
mainAgent: true
subagent: false
model: inherit
tools: [read_file]
mcpServers: []
skills: []
plugins: []
commandExecutionPolicy: "off"
---
Respond to the participant prompt using only the provided scientific console protocol.
"""
DENY = ["read_file(*)", "write_file(*)", "command(*)", "read_url(*)", "execute_url(*)", "mcp(*)"]
DENIAL = "tool call denied by pre-tool hook: Only the metered scientific console is available."


def configure(folder, evidence):
    definition = folder / ".agents/agents/scientific-console/agent.md"
    definition.parent.mkdir(parents=True)
    definition.write_text(AGENT)
    argv = [sys.executable, "-I", str(Path(__file__).with_name("agy_guard.py").resolve()), str(evidence / "hooks.jsonl")]
    hook = {"type": "command", "command": shlex.join(argv), "timeout": 10}
    hooks = {"scientific-console": {"enabled": True, "SessionStart": [hook],
                                    "PreToolUse": [{"matcher": ".*", "hooks": [hook]}]}}
    (folder / ".agents/hooks.json").write_text(json.dumps(hooks))
    (folder / "settings.json").write_text(json.dumps({"permissions": {"deny": DENY}}))


def parse_stream(events, hooks, model):
    if (not events or any(e.get("event") not in {"init", "step_update", "result"} for e in events)
            or events[0]["event"] != "init" or events[-1]["event"] != "result"
            or sum(e["event"] == "init" for e in events) != 1 or sum(e["event"] == "result" for e in events) != 1):
        raise ValueError("Missing or unexpected Antigravity events.")
    start, final = events[0], events[-1]["result"]
    session = start.get("conversation_id")
    if (start["init"].get("model") != model or start["init"].get("agent") != "scientific-console"
            or not session or final.get("conversation_id") != session or final.get("num_turns") != 1):
        raise ValueError("Antigravity model, agent or session does not match.")
    if (sum(h.get("event") == "SessionStart" for h in hooks) != 1
            or any(h.get("session") != session or h.get("event") not in {"SessionStart", "PreToolUse"} for h in hooks)):
        raise ValueError("Antigravity did not confirm the tool policy for this session.")
    steps = [e["step_update"] for e in events if e["event"] == "step_update"]
    calls, bills = {}, []
    for step in steps:
        kind = step.get("step_type")
        if step.get("conversation_id") != session or kind not in {"user_input", "agent_response", "tool"}:
            raise ValueError("Unexpected native action or session.")
        if kind == "tool":
            if step.get("tool_name") != "read_file" or step.get("state") not in {"ACTIVE", "ERROR"}:
                raise ValueError("Antigravity reported an uncontrolled native tool.")
            calls[step["step_index"]] = step
        if kind == "agent_response" and step.get("state") == "ERROR":
            raise ValueError("Antigravity reported an interrupted model response.")
        if kind == "agent_response" and step.get("state") == "DONE":
            bills.append(step.get("usage", {}).get("output_tokens"))
    for call in calls.values():
        if call["state"] != "ERROR" or call.get("tool_info", {}).get("error", {}).get("message") != DENIAL:
            raise ValueError("A native read was not proven to have been denied.")
    if Counter(c["tool_name"] for c in calls.values()) != Counter(h.get("tool") for h in hooks if h["event"] == "PreToolUse"):
        raise ValueError("The hook log does not cover every attempted native tool.")
    usage, reply = final.get("usage", {}), final.get("response")
    keys = ("input_tokens", "output_tokens", "thinking_tokens", "total_tokens")
    if (final.get("status") != "SUCCESS" or not isinstance(reply, str) or not reply.strip()
            or any(type(usage.get(k)) is not int or usage[k] < 0 for k in keys)
            or usage["thinking_tokens"] > usage["output_tokens"] or usage["input_tokens"] + usage["output_tokens"] != usage["total_tokens"]
            or not bills or any(type(b) is not int or b < 0 for b in bills) or sum(bills) != usage["output_tokens"]):
        raise ValueError("Antigravity did not return a completed response with reconciled token usage.")
    return reply, usage["output_tokens"]


class Antigravity:
    def __init__(self, model, effort):
        self.cli, self.model, self.effort = executable("agy"), model, effort
        self.env = environment(("DBUS_SESSION_BUS_ADDRESS",))

    def check_login(self):
        with tempfile.TemporaryDirectory(prefix="brain-agy-") as cwd:
            version = subprocess.run([self.cli, "version"], cwd=cwd, env=self.env, check=True,
                                     text=True, capture_output=True, timeout=20)
            account = subprocess.run([self.cli, "usage", "--json"], cwd=cwd, env=self.env,
                                     capture_output=True, timeout=25)
            if account.returncode or json.loads(account.stdout).get("status") != "SUCCESS":
                raise ValueError("Sign in to Antigravity on the evaluation host and check 'agy usage --json'.")
        return version.stdout.strip()

    def completion(self, prompt, limit, deadline, evidence):
        evidence.mkdir(mode=0o700)
        with tempfile.TemporaryDirectory(prefix="brain-agy-") as cwd:
            folder = Path(cwd)
            configure(folder, evidence)
            argv = [self.cli, "--model", self.model, "--effort", self.effort, "--agent", "scientific-console",
                    "--sandbox", "--settings", str(folder / "settings.json"), "--disable-slash-commands",
                    "--print-timeout", f"{math.ceil(left(deadline))}s", "--input-format", "stream-json",
                    "--output-format", "stream-json"]
            payload = json.dumps({"event": "user", "message": {"content": prompt}}).encode() + b"\n"
            path = invoke(argv, payload, cwd, self.env, deadline, evidence)
        events = [json.loads(line) for line in path.read_bytes().splitlines() if line.strip()]
        hooks = [json.loads(line) for line in (evidence / "hooks.jsonl").read_bytes().splitlines()]
        return parse_stream(events, hooks, self.model)
