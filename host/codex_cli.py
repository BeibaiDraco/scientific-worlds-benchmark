"""Use a fresh, signed-in Codex app-server thread for one model reply."""
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import tempfile
import tomllib

from harness_io import MAX_BYTES, environment, executable, kill_group, left
from interrupts import guarded

DISABLED = ("shell_tool", "unified_exec", "multi_agent", "apps", "plugins", "browser_use",
            "browser_use_external", "in_app_browser", "goals", "skill_search", "tool_suggest",
            "shell_snapshot", "hooks", "memories", "external_agent_memory_import", "skill_mcp_dependency_install",
            "view_image", "image_generation", "code_mode", "code_mode_host")
ITEMS = {"userMessage", "reasoning", "agentMessage"}


def configured_mcp_names():
    directory = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    path = directory / "config.toml"
    if not path.is_file():
        return []
    with path.open("rb") as fp:
        names = tomllib.load(fp).get("mcp_servers", {}).keys()
    for name in names:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError("Use a clean Codex profile for the benchmark.")
    return tuple(names)


class Protocol:
    def __init__(self, proc, deadline):
        self.proc, self.deadline, self.buffer, self.size = proc, deadline, bytearray(), 0
        os.set_blocking(proc.stdin.fileno(), False)
        os.set_blocking(proc.stdout.fileno(), False)

    def ready(self, stream, mask):
        with selectors.DefaultSelector() as selector:
            selector.register(stream, mask)
            if not selector.select(left(self.deadline)):
                raise TimeoutError("Codex timed out. Usage is unknown.")

    def send(self, message):
        payload = memoryview(json.dumps(message).encode() + b"\n")
        while payload:
            self.ready(self.proc.stdin, selectors.EVENT_WRITE)
            payload = payload[os.write(self.proc.stdin.fileno(), payload):]

    def read(self):
        while b"\n" not in self.buffer:
            self.ready(self.proc.stdout, selectors.EVENT_READ)
            chunk = os.read(self.proc.stdout.fileno(), 65536)
            if not chunk:
                raise ValueError("Codex closed before completing the request.")
            self.size += len(chunk)
            if self.size > MAX_BYTES:
                raise ValueError("Codex transcript exceeds 16 MiB.")
            self.buffer.extend(chunk)
        line, _, rest = self.buffer.partition(b"\n")
        self.buffer = rest
        return json.loads(line)

    def rpc(self, index, method, params):
        self.send({"id": index, "method": method, "params": params})
        while True:
            row = self.read()
            if "method" in row and "id" in row:
                raise ValueError("Codex requested a native action.")
            if row.get("id") == index:
                if "error" in row:
                    raise ValueError(f"Codex rejected {method} (RPC {row['error'].get('code')}).")
                return row["result"]
            if row.get("method") in {"error", "model/rerouted"}:
                raise ValueError(f"Codex reported {row['method']}.")


def collect(protocol, thread, log):
    turn_id, observed_id, start, terminal, usage = None, None, None, None, None
    messages = {}
    while not (turn_id and start and terminal and usage):
        row = protocol.read()
        method, params = row.get("method", ""), row.get("params", {})
        if "id" in row:
            if method or row["id"] != 5 or "result" not in row or turn_id:
                raise ValueError("Unexpected Codex action or rejected turn.")
            turn_id = row["result"]["turn"]["id"]
            if not turn_id or (observed_id and turn_id != observed_id):
                raise ValueError("Codex acknowledged a different turn.")
            log.write(json.dumps({"accepted_turn": turn_id}) + "\n")
            continue
        if method in {"error", "model/rerouted", "model/verification"}:
            raise ValueError(f"Codex reported {method}.")
        if method not in {"turn/started", "turn/completed", "item/started", "item/completed", "thread/tokenUsage/updated"}:
            continue
        if params.get("threadId") != thread:
            raise ValueError("Codex returned an event for another thread.")
        observed = params["turn"]["id"] if method.startswith("turn/") else params.get("turnId")
        if not observed or observed != (turn_id or observed_id or observed):
            raise ValueError("Codex returned an event for another turn.")
        observed_id = observed
        log.write(json.dumps(row) + "\n")
        if method == "turn/started":
            start = observed
        elif method == "turn/completed":
            terminal = params["turn"]
            if terminal["status"] != "completed" or any(i["type"] not in ITEMS for i in terminal.get("items", [])):
                raise ValueError("Codex did not finish a text-only model turn.")
        elif method == "thread/tokenUsage/updated":
            totals = params["tokenUsage"]["total"]
            keys = ("inputTokens", "outputTokens", "reasoningOutputTokens", "totalTokens")
            if (any(type(totals.get(k)) is not int or totals[k] < 0 for k in keys)
                    or totals["inputTokens"] + totals["outputTokens"] != totals["totalTokens"]
                    or totals["reasoningOutputTokens"] > totals["outputTokens"]
                    or (usage and any(totals[k] < usage[k] for k in keys))):
                raise ValueError("Invalid Codex token accounting.")
            segment = params["tokenUsage"]["last"]
            if totals != usage and any(type(segment.get(k)) is not int or
                                       totals[k] - (usage[k] if usage else 0) != segment[k] for k in keys):
                raise ValueError("Codex cumulative and per-response usage disagree.")
            usage = totals
        else:
            item = params["item"]
            if item["type"] not in ITEMS:
                raise ValueError(f"Codex used an out-of-band tool ({item['type']}).")
            if method == "item/completed" and item["type"] == "agentMessage" and item.get("phase") == "final_answer":
                if item["id"] in messages and messages[item["id"]] != item["text"]:
                    raise ValueError("Conflicting final Codex messages.")
                messages[item["id"]] = item["text"]
    if start != turn_id or terminal["id"] != turn_id or len(messages) != 1 or not usage["outputTokens"]:
        raise ValueError("Codex did not return one attributable final answer and measured usage.")
    for item in terminal.get("items", []):
        if item["type"] == "agentMessage" and item.get("phase") == "final_answer" and messages.get(item["id"]) != item["text"]:
            raise ValueError("Codex terminal reply conflicts with the message event.")
    reply = next(iter(messages.values()))
    if not isinstance(reply, str) or not reply.strip():
        raise ValueError("Empty Codex final reply.")
    return reply, usage["outputTokens"]


class Codex:
    def __init__(self, model, effort):
        self.cli, self.model, self.effort = executable("codex"), model, effort
        self.env = environment(("CODEX_HOME",))

    def check_login(self):
        with tempfile.TemporaryDirectory(prefix="brain-codex-") as cwd:
            auth = subprocess.run([self.cli, "login", "status"], cwd=cwd, env=self.env,
                                  capture_output=True, text=True, timeout=20)
            if auth.returncode or "logged in using chatgpt" not in (auth.stdout + auth.stderr).lower():
                raise ValueError("Use 'codex login' with ChatGPT on the evaluation host.")
            version = subprocess.run([self.cli, "--version"], cwd=cwd, env=self.env, capture_output=True,
                                     check=True, text=True, timeout=20)
        return version.stdout.strip()

    @guarded
    def completion(self, prompt, limit, deadline, evidence):
        evidence.mkdir(mode=0o700)
        argv = [self.cli, "-c", 'forced_login_method="chatgpt"', "-c", 'web_search="disabled"',
                "-c", "project_doc_max_bytes=0", "-c", 'history.persistence="none"',
                "-c", "model_provider=\"openai\"", "-c", "mcp_servers={}"]
        disabled_servers = configured_mcp_names()
        for name in disabled_servers:
            argv.extend(["-c", f"mcp_servers.{name}.enabled=false"])
        for feature in DISABLED:
            argv.extend(["--disable", feature])
        argv.extend(["--enable", "skip_host_skill_discovery", "app-server"])
        with (tempfile.TemporaryDirectory(prefix="brain-codex-") as cwd,
              (evidence / "stderr.txt").open("xb") as stderr,
              (evidence / "events.jsonl").open("x", buffering=1) as log):
            left(deadline)
            with subprocess.Popen(argv, cwd=cwd, env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=stderr, start_new_session=True) as proc:
                try:
                    client = Protocol(proc, deadline)
                    client.rpc(1, "initialize", {"clientInfo": {"name": "virtual_brain", "version": "1.2.0"}})
                    client.send({"method": "initialized", "params": {}})
                    account = client.rpc(2, "account/read", {"refreshToken": False}).get("account")
                    if not account or account.get("type") != "chatgpt":
                        raise ValueError("Codex did not confirm native ChatGPT sign-in.")
                    servers = client.rpc(3, "mcpServerStatus/list", {})
                    if (servers.get("nextCursor") or not isinstance(servers.get("data"), list)
                            or any(s.get("name") not in disabled_servers or s.get("tools") != {}
                                   or s.get("resources") != [] or s.get("resourceTemplates") != []
                                   for s in servers["data"])):
                        raise ValueError("Use a clean Codex profile without MCP servers.")
                    params = {"model": self.model, "modelProvider": "openai", "allowProviderModelFallback": False,
                              "approvalPolicy": "never", "sandbox": "read-only", "cwd": cwd, "ephemeral": True,
                              "config": {"model_reasoning_effort": self.effort, "project_doc_max_bytes": 0}}
                    created = client.rpc(4, "thread/start", params)
                    thread = created["thread"]
                    if (not thread.get("id") or thread.get("ephemeral") is not True or thread.get("turns") != []
                            or created.get("model") != self.model or created.get("modelProvider") != "openai"
                            or created.get("reasoningEffort") != self.effort or created.get("instructionSources")):
                        raise ValueError("Codex did not confirm the requested model, effort and fresh uncustomized thread.")
                    log.write(json.dumps({"thread": thread["id"], "model": self.model, "effort": self.effort,
                                          "account_type": "chatgpt"}) + "\n")
                    client.send({"id": 5, "method": "turn/start", "params": {"threadId": thread["id"],
                                 "model": self.model, "effort": self.effort, "approvalPolicy": "never",
                                 "sandboxPolicy": {"type": "readOnly"}, "input": [{"type": "text", "text": prompt}]}})
                    return collect(client, thread["id"], log)
                finally:
                    kill_group(proc)
