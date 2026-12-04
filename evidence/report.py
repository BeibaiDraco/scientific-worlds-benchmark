"""Rebuild the release scorecard from individual accepted sessions (no model calls)."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def matched_score(name, rows):
    """Compute delivery rates on precisely the fifteen shared worlds."""
    worlds = {f"{family}{i}" for family in "SBC" for i in range(1, 6)}
    if len(rows) != len(worlds) or {r["world"] for r in rows} != worlds:
        raise ValueError(f"{name}: expected one score per matched world.")
    if any(type(r["delivered"]) is not int or r["delivered"] not in (0, 1) for r in rows):
        raise ValueError(f"{name}: missing or invalid delivery.")
    family_totals = [sum(r["delivered"] for r in rows if r["world"][0] == family)
                     for family in "SBC"]
    wins = sum(family_totals)
    cells = [f"{total}/5" for total in family_totals]
    percent = f"{100 * wins / 15:.2f}".rstrip("0").rstrip(".")
    cells.append(f"**{wins}/15 ({percent}%)**")
    return "| " + " | ".join([name, *cells]) + " |"


def matched_rows():
    astra = json.loads((HERE / "sessions.json").read_bytes())
    registered = [r for r in astra if r["cohort"] == "registered" and r["condition"] == "M"]
    opus = json.loads((HERE / "opus-m.json").read_bytes())
    if (opus["model"], opus["effort"], opus["condition"], opus["wording"], opus["budget_hours"]) != (
        "claude-opus-5-5", "max", "M", "neural", 12
    ):
        raise ValueError("Unexpected Opus panel metadata.")
    return [matched_score("Astra 6.0 Max", registered),
            matched_score("Claude Opus 5.5 Max", opus["sessions"])]


def scorecard():
    rows = json.loads((HERE / "sessions.json").read_bytes())
    if len({r["session"] for r in rows}) != len(rows):
        raise ValueError("Duplicate session.")
    conditions = {arm: {"successes": 0, "sessions": 0} for arm in ("M", "N0", "F")}
    for row in rows:
        value = row["delivered"]
        if type(value) is not int or value not in (0, 1):
            raise ValueError("Invalid delivery.")
        cell = conditions[row["condition"]]
        cell["successes"] += value
        cell["sessions"] += 1
    for cell in conditions.values():
        cell["percent"] = 100 * cell["successes"] / cell["sessions"]
    return {"version": "1.0.0", "model": "gpt-6-astra", "effort": "max",
            "unit": "scored session", "budget_hours": sorted({r["budget_hours"] for r in rows}),
            "conditions": conditions, "distinct_M_success_worlds": len({
                r["world"] for r in rows if r["condition"] == "M" and r["delivered"]})}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare against the published scorecard.")
    args = parser.parse_args()
    result = scorecard()
    if args.check and result != json.loads((HERE / "scorecard.json").read_bytes()):
        raise SystemExit("Recalculated results differ from the published scorecard.")
    if args.check:
        cells = []
        for arm in ("M", "N0", "F"):
            cell = result["conditions"][arm]
            label = f'{cell["percent"]:g}% ({cell["successes"]}/{cell["sessions"]})'
            cells.append(f"**{label}**" if arm == "M" else label)
        row = "| Astra 6.0 Max · 10–12 active hours | " + " | ".join(cells) + " |"
        readme = (HERE.parent / "README.md").read_text().splitlines()
        if row not in readme:
            raise SystemExit("README table differs from the session records.")
        for line in matched_rows():
            if line not in readme:
                raise SystemExit("README matched panel differs from the session records.")
            print(line, file=sys.stderr)
    print(json.dumps(result, indent=2))
