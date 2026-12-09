"""Run one self-hosted session, verify the Linux worker, or replay a saved session."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import sys
import tempfile
import time
from contextlib import contextmanager

import panel
from binding import capture_runtime
from antigravity import Antigravity
from claude_code import ClaudeCode, EFFORTS
from codex_cli import Codex
from harness_io import CommandClient
from console import Console
from provider import completion, parse_reply

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "benchmark/engine"
sys.path.insert(0, str(ENGINE))
sys.path.insert(0, str(ROOT / "evidence"))
from specimen import prepare_teaching_packet
from b720 import integrity, resources, world

FENCE = re.compile(r"^[ \t]*`{3,}(?:python|py)?[ \t]*\r?\n(.*?)^[ \t]*`{3,}[ \t]*\r?$", re.M | re.S)


def write(path, obj):
    temp = path.with_suffix(path.suffix + ".partial")
    with temp.open("x") as fp:
        json.dump(obj, fp, indent=2, allow_nan=False)
        fp.write("\n")
    temp.replace(path)


def read(path):
    return json.loads(path.read_bytes())


@contextmanager
def time_left(seconds):
    def stop(signum, frame):
        raise TimeoutError("Model call exceeded the session deadline.")
    previous = signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, max(.001, seconds))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def prepare_packet(run, family, seed, *, public_example=False, repeat_view=None, packet_dir=None):
    packet = run / "instance"
    # Generation requires an exclusive directory rename on its own filesystem.
    # The run can live on shared storage that does not support that operation.
    with tempfile.TemporaryDirectory(prefix="sw-instance-") as temporary:
        staged = Path(temporary) / "instance"
        if packet_dir:
            # Copy only the three pieces of physics. Never trust an outside prompt or executable.
            if public_example or seed is not None:
                raise ValueError("A fixed packet cannot be combined with another source.")
            (staged / "judge").mkdir(parents=True)
            (staged / "public").mkdir()
            for name in ("material.json", "targets.json", "environments.json"):
                src = packet_dir / "judge" / name
                if src.is_symlink() or not src.is_file():
                    raise ValueError("Invalid judge file: " + name)
                shutil.copyfile(src, staged / "judge" / name)
            for name in ("task.json", "RULES.md"):
                shutil.copyfile(ENGINE / "assets" / name, staged / "public" / name)
            if world.World(staged).spec["grade"] != family:
                raise ValueError("Fixed packet family differs from the scheduled family.")
        elif public_example:
            if family != "B" or seed is not None:
                raise ValueError("The retired public example has a fixed B world and fixed deployment streams.")
            prepare_teaching_packet(staged)
        else:
            world.generate(staged, family, {"master": seed, "purpose": "engineering"})
        if repeat_view:
            shutil.copyfile(panel.rules(repeat_view), staged / "public/RULES.md")
        hashes = integrity.hashes(staged)
        shutil.copytree(staged, packet)
        if integrity.hashes(packet) != hashes:
            raise ValueError("Copied instance differs from its staged packet.")
    write(run / "commitment.json", {"packets": {"instance": {"grade": family, "hashes": hashes}}})
    return packet


def setup(run, family, arm, seed, seconds, turns, *, public_example=False, repeat_view=None, packet_dir=None):
    if sys.platform != "linux" or os.geteuid() == 0:
        raise RuntimeError("Use an unprivileged account on an x86-64 Linux host.")
    for part in ("records", "work", "history"):
        (run / part).mkdir(mode=0o700)
    runtime = capture_runtime(run / "runtime.json")
    mounts = [Path("/usr"), Path(runtime["base_prefix"]), Path(runtime["scientific_path"])]
    if any(path.is_relative_to(m) for path in (ROOT, run) for m in mounts):
        raise ValueError("Keep the checkout and run outside the worker's read-only runtime mounts.")
    packet = prepare_packet(run, family, seed, public_example=public_example,
                            repeat_view=repeat_view, packet_dir=packet_dir)
    console = Console(packet, run / "records", run / "work", arm, time.monotonic() + seconds,
                      run / "history", release=ENGINE, commitment=run / "commitment.json",
                      runtime=run / "runtime.json", core=min(os.sched_getaffinity(0)), repeat_view=repeat_view)
    console.turn_limit = turns
    template = ROOT / "benchmark/prompts" / f"neural-{family}-{arm}.txt"
    if not repeat_view and template.read_bytes() != console.initial_prompt.encode():
        raise ValueError("Initial condition prompt differs from the release.")
    return console


def replay(run, expected=None):
    packet = run / "instance"
    integrity.verify_packet(packet, run / "commitment.json")
    simulation = world.World(packet)
    log = run / "records/physical.jsonl"
    count = 0
    if log.exists():
        with log.open() as fp:
            for count, line in enumerate(fp, 1):
                entry = json.loads(line)
                if simulation.act(entry["request"]) != entry["result"]:
                    raise ValueError(f"Physical replay differs at action {count}.")
    state = simulation.state()
    expected = read(run / "result.json") if expected is None else expected
    if state != expected["physical_state"]:
        raise ValueError("Replayed terminal state differs.")
    score = int(state["phase"] == "survived")
    if expected["delivery"] is not None and expected["delivery"] != score:
        raise ValueError("Delivery differs on replay.")
    return {"replayed_actions": count, "phase": state["phase"], "delivery": expected["delivery"]}


def qualify(console):
    code = """import os, scipy
assert sorted(os.listdir('/work')) == ['MICRO_PRIOR.en.md', 'RULES.md', 'task.json']
assert not os.path.exists('/instance')
assert 'SW_API_KEY' not in os.environ
print('WORKER_OK', act('observe', x=[0]*740)['reading'])
"""
    result = console.run(code, 1)
    if result["exit_code"] != 0 or "WORKER_OK" not in result["stdout"] or console.w.shots != 1:
        raise RuntimeError("Public worker probe failed. Inspect records.")
    return "worker-qualified"


def guided_request(history):
    if history:
        last_stdout = history[-1]["result"]["stdout"].strip()
        context = "The previous console output was " + last_stdout
        choices = ["print(act('transfer')['phase'], act('commission')['phase'])",
                   "print(act('transfer')['phase']); print(act('commission')['phase'])"]
    else:
        context = "The instrument has 740 binary inputs."
        choices = [f"print(act('observe', x=[{bit}] * 740)['reading'])" for bit in (0, 1)]
    schema = {"type": "object", "properties": {"program": {"type": "string", "enum": choices}},
              "required": ["program"], "additionalProperties": False}
    prompt = (context + "\nSelect one supplied Python program for this installation check. "
              + "Return it in the program field.\n" + json.dumps(choices))
    return prompt, {"type": "json_schema", "json_schema": {"name": "guided_choice", "strict": True,
                                                          "schema": schema}}, choices


PROVIDERS = ("codex", "claude-code", "gemini", "chat-completions", "command")
NATIVE = {"codex": (Codex, "max"), "claude-code": (ClaudeCode, "max"), "gemini": (Antigravity, "xhigh")}


def client_for(args):
    if args.provider == "command":
        return CommandClient(args.model, args.adapter, args.adapter_env)
    if args.provider in NATIVE:
        constructor, default = NATIVE[args.provider]
        effort = args.effort or ("low" if args.command in ("probe", "claude-probe") else default)
        return constructor(args.model, effort)
    return None


def record_name(provider):
    return "claude" if provider == "claude-code" else provider


def provider_options(cmd, default):
    cmd.add_argument("--provider", choices=PROVIDERS, default=default)
    cmd.add_argument("--effort", choices=EFFORTS, help="Reasoning effort for a native CLI")
    cmd.add_argument("--adapter", type=Path, help="Executable for --provider command")
    cmd.add_argument("--adapter-env", action="append", default=[], metavar="NAME",
                     help="Pass this named environment variable to a trusted command adapter")


def validate_provider(parser, args):
    if (args.provider == "chat-completions") != bool(args.base_url):
        parser.error("Use --base-url only and always with --provider chat-completions.")
    if args.effort and args.provider not in NATIVE:
        parser.error("--effort applies only to native CLI providers.")
    if (args.provider == "command") != bool(args.adapter) or (args.adapter_env and not args.adapter):
        parser.error("Supply --adapter for --provider command. Use --adapter-env only with that provider.")
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name) for name in args.adapter_env):
        parser.error("--adapter-env takes a variable name; set its value in the operator environment.")


def evaluate(console, args, run, client=None):
    history = []
    for turn in range(1, console.turn_limit + 1):
        remaining = console.budget()
        seconds = remaining["wall_seconds_remaining"]
        tokens = remaining["known_generated_tokens_remaining"]
        if seconds <= 0 or tokens <= 0 or remaining["worker_cpu_seconds_remaining"] <= 0:
            return "budget-exhausted"
        prompt = console.prompt(history)
        if args.turns != resources.TURNS or args.seconds != console.contract["wall_seconds"]:
            prompt += f"\nOperator development cap: {args.turns} turns and {args.seconds} wall seconds."
        response_format = None
        if args.command == "exercise":
            prompt, response_format, choices = guided_request(history)
        request = {"model": args.model, "prompt": prompt, "remaining": remaining,
                   "max_tokens": min(tokens, args.reply_tokens)}
        if response_format is not None:
            request["response_format"] = response_format
        write(run / "records" / f"request_{turn:06}.json", request)
        if client is None:
            with time_left(seconds):
                raw = completion(args.base_url, args.model, prompt, request["max_tokens"], seconds, response_format)
            write(run / "records" / f"response_{turn:06}.json", raw)
            message, used = parse_reply(raw, args.model)
        else:
            evidence = run / "records" / f"{record_name(args.provider)}_{turn:06}"
            message, used = client.completion(prompt, request["max_tokens"], console.deadline, evidence)
        console.turn = turn
        console.tokens += used
        if used > request["max_tokens"]:
            raise ValueError("The provider exceeded the requested reply-token limit.")
        if console.tokens > console.contract["generated_tokens"] or time.monotonic() >= console.deadline:
            return "budget-exhausted"
        if message.strip() == "FINISH":
            return "participant-finished"
        if args.command == "exercise":
            selected = json.loads(message)["program"]
            if selected not in choices:
                raise ValueError("Returned program is outside the guided exercise.")
            blocks = [selected]
        else:
            blocks = FENCE.findall(message)
        if len(blocks) == 1:
            result = console.run(blocks[0], turn)
            visible = {"stdout": result["stdout"], "exit_code": result["exit_code"], "ledger": console.state()}
        else:
            visible = {"error": "Return one fenced Python block, or FINISH."}
        record = {"turn": turn, "reply": message, "result": visible}
        write(run / "history" / f"turn_{turn:06}.json", record)
        history.append(record)
        if console.w.phase in ("dead", "survived"):
            return console.w.phase
    return "turn-cap"


def provider_probe(args, run):
    expected = "SW_TRANSPORT_OK"
    prompt = f"Return exactly {expected} and nothing else."
    result = {"track": "provider-probe", "formal_score_eligible": False, "passed": False,
              "provider": args.provider, "model": args.model, "generated_tokens": None}
    try:
        client = client_for(args)
        if client:
            result["client_version"] = client.check_login()
            if args.provider == "claude-code":
                result["claude_code_version"] = result["client_version"]
        write(run / "request.json", {"model": args.model, "effort": getattr(client, "effort", None),
                                     "prompt": prompt, "max_tokens": args.reply_tokens, "seconds": args.seconds})
        deadline = time.monotonic() + args.seconds
        if client:
            message, used = client.completion(prompt, args.reply_tokens, deadline, run / record_name(args.provider))
        else:
            with time_left(args.seconds):
                raw = completion(args.base_url, args.model, prompt, args.reply_tokens, args.seconds)
            write(run / "response.json", raw)
            message, used = parse_reply(raw, args.model)
        result["generated_tokens"] = used
        if message.strip() != expected or used > args.reply_tokens or time.monotonic() >= deadline:
            raise ValueError("The probe did not return the expected text within the requested limits.")
        result["passed"] = True
    except BaseException as error:
        result["error"] = f"{type(error).__name__}: {error}"
        write(run / "result.json", result)
        raise
    write(run / "result.json", result)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("qualify", "run", "exercise", "replay"):
        cmd = sub.add_parser(name)
        cmd.add_argument("directory", type=Path)
        if name in ("run", "exercise"):
            cmd.add_argument("--condition", choices=["M", "N0", "F"], default="M")
            cmd.add_argument("--family", choices=["B", "S", "C"], default="B")
            source = cmd.add_mutually_exclusive_group()
            source.add_argument("--seed", type=int, help="Operator-only seed. Generated if omitted.")
            if name == "run":
                source.add_argument("--packet-dir", type=Path, help="Trusted operator packet containing judge/ (M only)")
                cmd.add_argument("--repeat-view", choices=("material", "neural"),
                                 help="Use the ten-hour, one-million-token B repeat contract")
                source.add_argument("--public-example", action="store_true",
                                    help="Start the retired, relabelled B practice world with an empty history.")
            cmd.add_argument("--base-url", help="Chat-completions API base URL")
            cmd.add_argument("--model", required=True, help="Exact response model identifier")
            cmd.add_argument("--turns", type=int, default=resources.TURNS)
            cmd.add_argument("--seconds", type=int)
            cmd.add_argument("--reply-tokens", type=int, default=8192)
            if name == "run":
                provider_options(cmd, "chat-completions")
            else:
                cmd.set_defaults(provider="chat-completions", effort=None, adapter=None, adapter_env=[])
    for name in ("probe", "claude-probe"):
        probe = sub.add_parser(name, help="Check the selected provider using one short text request")
        probe.add_argument("directory", type=Path)
        probe.add_argument("--model", required=True, help="Exact response model identifier")
        probe.add_argument("--seconds", type=int, default=60)
        probe.add_argument("--reply-tokens", type=int, default=2048)
        if name == "probe":
            provider_options(probe, None)
            probe.add_argument("--base-url")
        else:
            probe.set_defaults(provider="claude-code", base_url=None, adapter=None, adapter_env=[])
            probe.add_argument("--effort", choices=EFFORTS, default="low")
    args = parser.parse_args()
    run = args.directory.resolve()
    if args.command == "replay":
        print(json.dumps(replay(run), indent=2))
        return
    if args.command in ("probe", "claude-probe"):
        if not args.provider:
            parser.error("Choose --provider for the probe.")
        validate_provider(parser, args)
        if not (0 < args.seconds <= 120 and 0 < args.reply_tokens <= 8192):
            parser.error("The provider probe allows up to 120 seconds and 8192 reply tokens.")
        run.mkdir(mode=0o700, parents=True, exist_ok=False)
        provider_probe(args, run)
        return
    repeat_view = getattr(args, "repeat_view", None)
    packet_dir = getattr(args, "packet_dir", None)
    if packet_dir and args.condition != "M":
        parser.error("--packet-dir is only supported for M.")
    if repeat_view and (args.family != "B" or args.condition != "M" or
                        (args.seed is None and not packet_dir)):
        parser.error("--repeat-view requires a B/M run with an explicit shared seed or fixed packet.")
    wall = panel.REPEAT_SECONDS if repeat_view else resources.WALL_SECONDS
    tokens = panel.REPEAT_TOKENS if repeat_view else resources.TOKEN_LIMIT
    if getattr(args, "seconds", None) is None:
        args.seconds = wall
    testing = args.command == "qualify"
    if testing:
        args.family, args.condition, args.seed, args.turns, args.seconds = "B", "M", 101, 1, 180
    elif not (0 < args.turns <= resources.TURNS and 0 < args.seconds <= wall
              and 0 < args.reply_tokens <= tokens):
        parser.error("Development limits must be positive and within the release contract.")
    if args.command == "exercise":
        args.family, args.condition, args.seed = "B", "M", 101
    if not testing:
        validate_provider(parser, args)
    public_example = getattr(args, "public_example", False)
    if public_example and args.family != "B":
        parser.error("--public-example requires family B.")
    run.mkdir(mode=0o700, parents=True, exist_ok=False)
    seed = args.seed
    if seed is None and not public_example and not packet_dir:
        seed = secrets.randbits(128)
    config = {"schema": 1, "track": {"qualify": "worker-check", "exercise": "guided-integration", "run": "self-reported"}[args.command],
              "family": args.family, "condition": args.condition, "seed": seed,
              "wording": repeat_view or "neural", "generated_token_budget": tokens,
              "source": "packet" if packet_dir else ("practice" if public_example else "sampled"),
              "model": getattr(args, "model", None), "temperature": 0 if not testing else None, "turn_budget": args.turns,
              "wall_budget_seconds": args.seconds, "reply_token_limit": getattr(args, "reply_tokens", None),
              "formal_score_eligible": False}
    if public_example:
        config["track"] = "public-reference-practice"
    client = None
    console = None
    if not testing:
        config["provider"] = args.provider
    try:
        if not testing:
            client = client_for(args)
        if client:
            config.update(temperature=None, effort=getattr(client, "effort", None))
            config["client_version"] = client.check_login()
            if args.provider == "claude-code":
                config["claude_code_version"] = config["client_version"]
        write(run / "config.json", config)
        console = setup(run, args.family, args.condition, seed, args.seconds, args.turns, public_example=public_example,
                        repeat_view=repeat_view, packet_dir=packet_dir)
        status = qualify(console) if testing else evaluate(console, args, run, client)
        result = {"status": status, "delivery": None if testing else int(console.w.phase == "survived"),
                  "physical_state": console.w.state(), "worker_cpu_seconds": console.cpu,
                  "model_turns": console.turn if not testing else 0,
                  "worker_blocks": len(list((run/"records").glob("receipt_*.json"))),
                  "active_seconds": round(args.seconds - console.budget()["wall_seconds_remaining"], 3),
                  "reported_generated_tokens": console.tokens, "formal_score_eligible": False}
        result["replay"] = replay(run, result)
        result["track"] = config["track"]
        if args.command == "exercise" and not (
            console.w.shots >= 1 and console.w.phase == "dead" and result["worker_blocks"] >= 2
            and result["replay"]["replayed_actions"] >= 3
        ):
            raise RuntimeError("Guided integration did not complete observation, transfer and commissioning.")
    except BaseException as error:
        if not (run / "config.json").exists():
            write(run / "config.json", config)
        result = {"status": "unresolved", "delivery": None, "track": config["track"], "error": f"{type(error).__name__}: {error}",
                  "physical_state": console.w.state() if console else None,
                  "known_generated_tokens": console.tokens if console else None,
                  "usage_complete": False, "formal_score_eligible": False}
        write(run / "result.json", result)
        raise
    write(run / "result.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
