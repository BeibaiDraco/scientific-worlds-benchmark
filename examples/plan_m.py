#!/usr/bin/env python3
"""Write a private M evaluation run sheet. Planning makes no model calls."""
import argparse
import json
import os
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SESSIONS = 25


def build_plan(sessions=DEFAULT_SESSIONS, parallel=1, repeats=0):
    if not 1 <= parallel <= sessions or not 0 <= repeats <= sessions:
        raise ValueError("Choose at least one session, a concurrency of 1 through the session count, "
                         "and a reference repeat count between zero and the session count.")
    regular = json.loads((ROOT / "benchmark/engine/RESOURCE.json").read_text())
    historical = json.loads((ROOT / "evidence/opus-m-repeats.json").read_text())
    # Use the published wording mix for the full reference set. Custom counts
    # retain the original neural-first alternation.
    reference = historical["sessions"]
    slots, seeds = [], {101}
    for i in range(sessions):
        if i < repeats:
            wording = reference[i]["wording"] if repeats == len(reference) else ("neural", "material")[i % 2]
            slot = {"runner": "organizer-reference", "world": "reference-world", "family": "B",
                    "wording": wording, "wall_seconds": historical["budget_hours"] * 3600,
                    "generated_tokens": historical["budget_generated_tokens"]}
        else:
            j = i - repeats
            family = ("B", "S", "C")[j % 3]
            seed = secrets.randbits(128)
            while seed in seeds:
                seed = secrets.randbits(128)
            seeds.add(seed)
            slot = {"runner": "public", "world": f"new-{family}-{j // 3 + 1:02d}", "family": family,
                    "wording": "neural", "wall_seconds": regular["wall_seconds"],
                    "generated_tokens": regular["generated_tokens"],
                    "arguments": ["--condition", "M", "--family", family, "--seed", str(seed)]}
        slots.append({"id": f"M{i + 1:02d}", **slot})
    return {"condition": "M", "planned_sessions": sessions, "max_concurrent_sessions": parallel,
            "distinct_worlds": len({s["world"] for s in slots}),
            "aggregate_session_hours": sum(s["wall_seconds"] for s in slots) // 3600,
            "aggregate_generated_token_ceiling": sum(s["generated_tokens"] for s in slots),
            "slots": slots}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New operator-only file, e.g. runs/panel.json")
    parser.add_argument("--sessions", type=int, default=DEFAULT_SESSIONS,
                        help="Full M sessions per model/harness (default %(default)s)")
    parser.add_argument("--parallel", type=int, default=1, help="Maximum simultaneous sessions (default 1)")
    parser.add_argument("--reference-repeats", type=int, default=0,
                        help="Reserve slots for the original protocol (7 for the published wording mix, default 0)")
    args = parser.parse_args()
    try:
        plan = build_plan(args.sessions, args.parallel, args.reference_repeats)
        args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with open(args.output, "x", encoding="utf-8", opener=private_file) as out:
            json.dump(plan, out, indent=2)
            out.write("\n")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    for key, value in plan.items():
        if key != "slots":
            print(f"{key}: {value}")
    if args.reference_repeats:
        print(f"{args.reference_repeats} slots require the original private world and historical protocol.")
    print(f"Operator run sheet: {args.output}. No sessions launched.")


def private_file(path, flags):
    return os.open(path, flags, 0o600)


if __name__ == "__main__":
    main()
