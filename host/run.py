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

from binding import capture_runtime
from claude_code import ClaudeCode, EFFORTS
from console import Console
from provider import completion, parse_reply

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "benchmark/engine"
sys.path.insert(0, str(ENGINE))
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


def prepare_packet(run, family, seed):
    packet = run / "instance"
    # Generation requires an exclusive directory rename on its own filesystem.
    # The run can live on shared storage that does not support that operation.
    with tempfile.TemporaryDirectory(prefix="sw-instance-") as temporary:
        staged = Path(temporary) / "instance"
        world.generate(staged, family, {"master": seed, "purpose": "engineering"})
        hashes = integrity.hashes(staged)
        shutil.copytree(staged, packet)
        if integrity.hashes(packet) != hashes:
            raise ValueError("Copied instance differs from its staged packet.")
    write(run / "commitment.json", {"packets": {"instance": {"grade": family, "hashes": hashes}}})
    return packet


def setup(run, family, arm, seed, seconds, turns):
    if sys.platform != "linux" or os.geteuid() == 0:
        raise RuntimeError("Use an unprivileged account on an x86-64 Linux host.")
    for part in ("records", "work", "history"):
        (run / part).mkdir(mode=0o700)
    runtime = capture_runtime(run / "runtime.json")
    mounts = [Path("/usr"), Path(runtime["base_prefix"]), Path(runtime["scientific_path"])]
    if any(path.is_relative_to(m) for path in (ROOT, run) for m in mounts):
        raise ValueError("Keep the checkout and run outside the worker's read-only runtime mounts.")
    packet = prepare_packet(run, family, seed)
    console = Console(packet, run / "records", run / "work", arm, time.monotonic() + seconds,
                      run / "history", release=ENGINE, commitment=run / "commitment.json",
                      runtime=run / "runtime.json", core=min(os.sched_getaffinity(0)))
    console.turn_limit = turns
    template = ROOT / "benchmark/prompts" / f"neural-{family}-{arm}.txt"
    if template.read_bytes() != console.initial_prompt.encode():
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


def evaluate(console, args, run, claude=None):
    history = []
    for turn in range(1, console.turn_limit + 1):
        remaining = console.budget()
        seconds = remaining["wall_seconds_remaining"]
        tokens = remaining["known_generated_tokens_remaining"]
        if seconds <= 0 or tokens <= 0 or remaining["worker_cpu_seconds_remaining"] <= 0:
            return "budget-exhausted"
        prompt = console.prompt(history)
        if args.turns != resources.TURNS or args.seconds != resources.WALL_SECONDS:
            prompt += f"\nOperator development cap: {args.turns} turns and {args.seconds} wall seconds."
        response_format = None
        if args.command == "exercise":
            prompt, response_format, choices = guided_request(history)
        request = {"model": args.model, "prompt": prompt, "remaining": remaining,
                   "max_tokens": min(tokens, args.reply_tokens)}
        if response_format is not None:
            request["response_format"] = response_format
        write(run / "records" / f"request_{turn:06}.json", request)
        if claude is None:
            with time_left(seconds):
                raw = completion(args.base_url, args.model, prompt, request["max_tokens"], seconds, response_format)
            write(run / "records" / f"response_{turn:06}.json", raw)
            message, used = parse_reply(raw, args.model)
        else:
            evidence = run / "records" / f"claude_{turn:06}"
            message, used = claude.completion(prompt, request["max_tokens"], console.deadline, evidence)
        console.turn = turn
        console.tokens += used
        if console.tokens > resources.TOKEN_LIMIT or time.monotonic() >= console.deadline:
            return "budget-exhausted"
        if claude is not None and used > request["max_tokens"]:
            raise ValueError("Claude Code exceeded the requested reply-token limit.")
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


def claude_probe(args, run):
    expected = "SW_TRANSPORT_OK"
    prompt = f"Return exactly {expected} and nothing else."
    result = {"track": "provider-probe", "formal_score_eligible": False, "passed": False,
              "generated_tokens": None}
    try:
        claude = ClaudeCode(args.model, args.effort)
        result["claude_code_version"] = claude.check_login()
        write(run / "request.json", {"model": args.model, "effort": args.effort, "prompt": prompt,
                                     "max_tokens": args.reply_tokens, "seconds": args.seconds})
        deadline = time.monotonic() + args.seconds
        message, used = claude.completion(prompt, args.reply_tokens, deadline, run / "claude")
        result.update(model=args.model, generated_tokens=used)
        if message.strip() != expected or used > args.reply_tokens or time.monotonic() >= deadline:
            raise ValueError("Claude Code probe did not return the expected text within the requested limits.")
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
            cmd.add_argument("--seed", type=int, help="Operator-only seed. Generated if omitted.")
            cmd.add_argument("--base-url", help="Chat-completions API base URL")
            cmd.add_argument("--model", required=True, help="Exact response model identifier")
            cmd.add_argument("--turns", type=int, default=resources.TURNS)
            cmd.add_argument("--seconds", type=int, default=resources.WALL_SECONDS)
            cmd.add_argument("--reply-tokens", type=int, default=8192)
            if name == "run":
                cmd.add_argument("--provider", choices=["chat-completions", "claude-code"], default="chat-completions")
                cmd.add_argument("--effort", choices=EFFORTS, help="Claude Code reasoning effort (default: max)")
    probe = sub.add_parser("claude-probe", help="Make one bounded public Claude Code request")
    probe.add_argument("directory", type=Path)
    probe.add_argument("--model", required=True, help="Exact response model identifier")
    probe.add_argument("--effort", choices=EFFORTS, default="low")
    probe.add_argument("--seconds", type=int, default=60)
    probe.add_argument("--reply-tokens", type=int, default=2048)
    args = parser.parse_args()
    run = args.directory.resolve()
    if args.command == "replay":
        print(json.dumps(replay(run), indent=2))
        return
    if args.command == "claude-probe":
        if not (0 < args.seconds <= 120 and 0 < args.reply_tokens <= 8192):
            parser.error("The provider probe allows up to 120 seconds and 8192 reply tokens.")
        run.mkdir(mode=0o700, parents=True, exist_ok=False)
        claude_probe(args, run)
        return
    testing = args.command == "qualify"
    use_claude = getattr(args, "provider", None) == "claude-code"
    if testing:
        args.family, args.condition, args.seed, args.turns, args.seconds = "B", "M", 101, 1, 180
    elif not (0 < args.turns <= resources.TURNS and 0 < args.seconds <= resources.WALL_SECONDS
              and 0 < args.reply_tokens <= resources.TOKEN_LIMIT):
        parser.error("Development limits must be positive and within the release contract.")
    if args.command == "exercise":
        args.family, args.condition, args.seed = "B", "M", 101
    if use_claude and args.base_url is not None:
        parser.error("Claude Code connects through its native login. Omit --base-url.")
    if not testing and not use_claude and not args.base_url:
        parser.error("Supply --base-url for the chat-completions provider.")
    if not use_claude and getattr(args, "effort", None) is not None:
        parser.error("--effort applies to --provider claude-code.")
    run.mkdir(mode=0o700, parents=True, exist_ok=False)
    seed = args.seed if args.seed is not None else secrets.randbits(128)
    config = {"schema": 1, "track": {"qualify": "worker-check", "exercise": "guided-integration", "run": "self-reported"}[args.command],
              "family": args.family, "condition": args.condition, "seed": seed,
              "model": getattr(args, "model", None), "temperature": 0 if not testing else None, "turn_budget": args.turns,
              "wall_budget_seconds": args.seconds, "reply_token_limit": getattr(args, "reply_tokens", None),
              "formal_score_eligible": False}
    if use_claude:
        config.update(provider="claude-code", effort=args.effort or "max", temperature=None)
    claude = None
    console = None
    try:
        if use_claude:
            claude = ClaudeCode(args.model, config["effort"])
            config["claude_code_version"] = claude.check_login()
        write(run / "config.json", config)
        console = setup(run, args.family, args.condition, seed, args.seconds, args.turns)
        status = qualify(console) if testing else evaluate(console, args, run, claude)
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
        result = {"status": "unresolved", "delivery": None, "error": f"{type(error).__name__}: {error}",
                  "physical_state": console.w.state() if console else None,
                  "known_generated_tokens": console.tokens if console else None,
                  "usage_complete": False, "formal_score_eligible": False}
        write(run / "result.json", result)
        raise
    write(run / "result.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
