"""Run an official, signed-in Claude Code CLI with a tool-free benchmark prompt."""

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from interrupts import guarded


EFFORTS = ("low", "medium", "high", "xhigh", "max")
SYSTEM_PROMPT = "Follow the Scientific Worlds instructions in the user message."
MAX_TRANSCRIPT_BYTES = 16 * 1024 * 1024


def environment():
    # Keep native sign-in and certificate discovery without inheriting API
    # credentials, model overrides, or settings from the operator's shell.
    names = ("HOME", "PATH", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR",
             "CLAUDE_CONFIG_DIR", "XDG_RUNTIME_DIR", "SSL_CERT_FILE", "SSL_CERT_DIR",
             "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy")
    env = {name: os.environ[name] for name in names if name in os.environ}
    env.update(CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
    return env


def parse_stream(events, model, returncode):
    if any(not isinstance(event, dict) for event in events):
        raise ValueError("Invalid Claude Code event.")
    init = [event for event in events if event.get("type") == "system" and event.get("subtype") == "init"]
    finals = [event for event in events if event.get("type") == "result"]
    if returncode != 0 or len(finals) != 1:
        raise ValueError(f"Claude Code did not complete successfully (exit {returncode}).")
    final = finals[0]
    if final.get("is_error") is not False or final.get("subtype") != "success":
        raise ValueError("Claude Code returned an unsuccessful result.")
    expected = {"model": model, "tools": [], "mcp_servers": [], "apiKeySource": "none"}
    if len(init) != 1 or any(init[0].get(key) != value for key, value in expected.items()):
        raise ValueError("Claude Code did not confirm the requested model, subscription and empty tool inventory.")
    session = init[0].get("session_id")
    if not isinstance(session, str) or not session or final.get("session_id") != session:
        raise ValueError("Claude Code session binding is missing or inconsistent.")

    replies = [event for event in events if event.get("type") == "assistant"]
    if not replies or any(event.get("session_id") != session for event in replies):
        raise ValueError("Missing assistant response for the Claude Code session.")
    for event in replies:
        message = event.get("message")
        if not isinstance(message, dict) or message.get("model") != model:
            raise ValueError("Claude Code returned a different model ID.")
        content = message.get("content")
        if not isinstance(content, list) or any(
            not isinstance(block, dict) or block.get("type") not in {"text", "thinking", "redacted_thinking"}
            for block in content
        ):
            raise ValueError("Claude Code response contains a tool call or unsupported content.")
    if any(event.get("type") in {"tool_progress", "tool_use_summary"} for event in events):
        raise ValueError("Claude Code reported native tool execution.")
    if any(event.get("rate_limit_info", {}).get("isUsingOverage") is True for event in events
           if event.get("type") == "rate_limit_event"):
        raise ValueError("Claude Code reported subscription overage.")

    usage = final.get("usage")
    used = usage.get("output_tokens") if isinstance(usage, dict) else None
    by_model = final.get("modelUsage")
    if (type(used) is not int or used < 0 or not isinstance(by_model, dict) or set(by_model) != {model}
        or not isinstance(by_model[model], dict) or type(by_model[model].get("outputTokens")) is not int
        or by_model[model]["outputTokens"] != used):
        raise ValueError("Claude Code output-token totals are missing or inconsistent.")
    reply = final.get("result")
    if not isinstance(reply, str):
        raise ValueError("Claude Code did not return assistant text.")
    return reply, used


class ClaudeCode:
    def __init__(self, model, effort):
        executable = shutil.which("claude")
        if executable is None:
            raise RuntimeError("Install the official Claude Code CLI and make 'claude' available on PATH.")
        self.executable = str(Path(executable).absolute())
        self.model = model
        self.effort = effort
        self.env = environment()

    def check_login(self):
        # The official client reads its existing sign-in. Only retain the CLI
        # version because the authentication status can contain account details.
        with tempfile.TemporaryDirectory(prefix="sw-claude-") as cwd:
            auth = subprocess.run([self.executable, "auth", "status", "--json"], cwd=cwd, env=self.env,
                                  capture_output=True, timeout=20)
            if auth.returncode != 0:
                raise RuntimeError("Sign in with your Claude subscription using 'claude auth login' on this host.")
            status = json.loads(auth.stdout)
            if (status.get("loggedIn") is not True or status.get("authMethod") != "claude.ai"
                or status.get("apiProvider") != "firstParty" or status.get("apiKeySource") is not None):
                raise RuntimeError("The benchmark requires a native Claude subscription login on this host.")
            version = subprocess.run([self.executable, "--version"], cwd=cwd, env=self.env,
                                     capture_output=True, check=True, text=True, timeout=20)
        return version.stdout.strip()

    @guarded
    def completion(self, prompt, limit, deadline, evidence):
        evidence.mkdir(mode=0o700)
        transcript = evidence / "events.jsonl"
        command = [self.executable, "-p", "--safe-mode", "--restricted", "--tools", "",
                   "--strict-mcp-config", "--disallowed-tools", "mcp__*", "--disable-slash-commands",
                   "--no-chrome", "--no-session-persistence", "--permission-mode", "dontAsk",
                   "--permission-prompts", "none", "--max-turns", "1",
                   "--settings", '{"disableClaudeAiConnectors":true}', "--model", self.model,
                   "--effort", self.effort, "--output-format", "stream-json", "--verbose",
                   "--system-prompt", SYSTEM_PROMPT]
        with (tempfile.TemporaryDirectory(prefix="sw-claude-") as cwd,
              transcript.open("xb") as stdout, (evidence / "stderr.txt").open("xb") as stderr):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Deadline expired before launching Claude Code.")
            env = dict(self.env, CLAUDE_CODE_MAX_OUTPUT_TOKENS=str(limit), CLAUDE_CODE_MAX_RETRIES="0",
                       API_TIMEOUT_MS=str(max(1, int(1000 * remaining))))
            with subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=stdout,
                                  stderr=stderr, start_new_session=True) as process:
                try:
                    process.communicate(prompt.encode(), timeout=max(.001, deadline - time.monotonic()))
                except BaseException as error:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
                    if isinstance(error, subprocess.TimeoutExpired):
                        raise TimeoutError("Claude Code exceeded the deadline. Usage is unknown.") from None
                    raise
        if transcript.stat().st_size > MAX_TRANSCRIPT_BYTES:
            raise ValueError("Claude Code output exceeds the 16 MiB transcript limit.")
        # Parse after closing stdout so failures retain the precise bytes received.
        with transcript.open("rb") as stream:
            events = [json.loads(line) for line in stream if line.strip()]
        return parse_stream(events, self.model, process.returncode)
