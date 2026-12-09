#!/usr/bin/env python3
"""Write a private M evaluation run sheet. Planning makes no model calls."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import panel

DEFAULT_SESSIONS = 25


def build_plan(sessions=DEFAULT_SESSIONS, parallel=1, repeats=None):
    matched = sessions == DEFAULT_SESSIONS and repeats is None
    repeats = 0 if repeats is None else repeats
    if not 1 <= parallel <= sessions or not 0 <= repeats <= sessions:
        raise ValueError("Choose at least one session, a concurrency of 1 through the session count, "
                         "and a reference repeat count between zero and the session count.")
    regular = json.loads((ROOT / "benchmark/engine/RESOURCE.json").read_text())
    historical = json.loads((ROOT / "evidence/opus-m-repeats.json").read_text())
    slots, seeds = [], {101}

    def fresh():
        seed = secrets.randbits(128)
        while seed in seeds:
            seed = secrets.randbits(128)
        seeds.add(seed)
        return seed

    if matched:
        shared = fresh()
        for label, group, family, wording in panel.design():
            repeat = group == "repeat"
            arguments = ["--condition", "M", "--family", family]
            if repeat:
                arguments += ["--repeat-view", wording]
            arguments += ["--seed", str(shared if repeat else fresh())]
            slots.append(dict(id=f"M{len(slots)+1:02d}", runner="public", group=group, label=label,
                              world="new-repeat-B" if repeat else "new-" + label, family=family,
                              wording=wording, arguments=arguments,
                              wall_seconds=panel.REPEAT_SECONDS if repeat else regular["wall_seconds"],
                              generated_tokens=panel.REPEAT_TOKENS if repeat else regular["generated_tokens"]))
    else:
        # Preserve prior custom plans. A reservation never substitutes a fresh draw.
        reference = historical["sessions"]
        for i in range(sessions):
            if i < repeats:
                wording = reference[i]["wording"] if repeats == len(reference) else ("neural", "material")[i % 2]
                slot = {"runner": "organizer-reference", "world": "reference-world", "family": "B",
                        "wording": wording, "wall_seconds": historical["budget_hours"] * 3600,
                        "generated_tokens": historical["budget_generated_tokens"]}
            else:
                j = i - repeats
                family = ("B", "S", "C")[j % 3]
                slot = {"runner": "public", "world": f"new-{family}-{j // 3 + 1:02d}", "family": family,
                        "wording": "neural", "wall_seconds": regular["wall_seconds"],
                        "generated_tokens": regular["generated_tokens"],
                        "arguments": ["--condition", "M", "--family", family, "--seed", str(fresh())]}
            slots.append({"id": f"M{i + 1:02d}", **slot})
    design = "public-7+15+3" if matched else ("organizer-reservations" if repeats else "public-all-fresh")
    return {"condition": "M", "design": design, "planned_sessions": sessions, "max_concurrent_sessions": parallel,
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--all-fresh", action="store_true", help="Sample a different 12-hour world for every session")
    mode.add_argument("--reference-repeats", type=int,
                        help="Legacy organizer reservations followed by new draws (0 means all fresh)")
    args = parser.parse_args()
    try:
        plan = build_plan(args.sessions, args.parallel, 0 if args.all_fresh else args.reference_repeats)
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
