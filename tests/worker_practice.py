"""Run all public connections through the real Linux worker with synthetic model replies."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
sys.path.insert(0, str(FIXTURES))
from answers import answer


class ModelServer(BaseHTTPRequestHandler):
    def do_POST(self):
        assert self.path == "/v1/chat/completions"
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        reply = {"model": req["model"], "usage": {"completion_tokens": 13},
                 "choices": [{"message": {"content": answer(req["messages"][0]["content"])}}]}
        body = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def run_all(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    with ThreadingHTTPServer(("127.0.0.1", 0), ModelServer) as server:
        serving = threading.Thread(target=server.serve_forever, daemon=True)
        serving.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/v1"
            env = {**os.environ, "PATH": str(FIXTURES) + os.pathsep + os.environ["PATH"],
                   "CODEX_HOME": str(directory / "fixture-profile"), "MODEL_BASE_URL": url}
            env.pop("SW_API_KEY", None)
            routes = {"codex": [], "gemini": [], "claude-code": [], "chat-completions": ["--base-url", url],
                      "command": ["--adapter", str(ROOT / "examples/http_harness.py"), "--adapter-env", "MODEL_BASE_URL"]}
            # Both repeat views use the same public fixture. No private packets or live models.
            cases = [(name, name) for name in routes] + [
                ("public-reference-practice", "command"), ("material", "gemini"), ("neural", "gemini")]
            for label, name in cases:
                run = directory / label
                flags = routes[name]
                source = ["--public-example"] if label == "public-reference-practice" else ["--seed", "101"]
                repeat = label in ("material", "neural")
                limits = [] if repeat else ["--turns", "2", "--seconds", "180"]
                if repeat:
                    source = ["--packet-dir", str(directory / "gemini/instance"), "--repeat-view", label]
                model = "fixture-claude" if name == "claude-code" else "fixture-model"
                cli = [sys.executable, str(ROOT / "host/run.py")]
                subprocess.run([*cli, "run", str(run), "--provider", name, "--model", model, *flags,
                                "--family", "B", "--condition", "M", *source, *limits, "--reply-tokens", "2048"], env=env, check=True,
                               stdout=subprocess.DEVNULL, timeout=210)
                proc = subprocess.run([*cli, "replay", str(run)], check=True, capture_output=True, timeout=45)
                expected = {"replayed_actions": 3, "phase": "dead", "delivery": 0}
                result = json.loads((run / "result.json").read_bytes())
                assert json.loads(proc.stdout) == result["replay"] == expected, (label, result)
                assert result["track"] == ("public-reference-practice" if label == "public-reference-practice"
                                           else "self-reported")
                assert result["physical_state"]["shots"] == 1 and result["worker_blocks"] == result["model_turns"] == 2
                assert result["reported_generated_tokens"] == 26 and result["formal_score_eligible"] is False
                if repeat:
                    config = json.loads((run / "config.json").read_bytes())
                    request = json.loads((run / "records/request_000001.json").read_bytes())
                    assert config["wall_budget_seconds"] == 36000 and config["wording"] == label
                    assert request["remaining"]["known_generated_tokens_remaining"] == 1000000
                    assert request["prompt"].startswith((run / "records/initial_prompt.txt").read_text())
                    assert "Operator development cap" not in request["prompt"]
                    assert (run / "work/RULES.md").read_bytes() == (run / "instance/public/RULES.md").read_bytes()
                turn = json.loads((run / "history/turn_000002.json").read_bytes())
                assert "PERSISTED_OBSERVATION=" in turn["result"]["stdout"], name
                print(f"{label}: two worker turns, one observation and three replayed actions", flush=True)
        finally:
            server.shutdown()
            serving.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Fresh output directory")
    run_all(parser.parse_args().directory.resolve())
