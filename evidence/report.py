"""Rebuild the release scorecard from individual accepted sessions (no model calls)."""
import argparse
import json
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


def publication_scores(historical):
    """Compute each model's current pool directly from its scored session ledger."""
    astra = historical["conditions"]["M"]
    opus = json.loads((HERE / "opus-m.json").read_bytes())
    matched_rows()  # Validates Opus metadata, unique worlds and binary deliveries.
    counts = {"Astra 6.0 Max": (astra["successes"], astra["sessions"]),
              "Claude Opus 5.5 Max": (sum(r["delivered"] for r in opus["sessions"]), len(opus["sessions"]))}
    return {name: {"successes": wins, "scored": n, "percent": 100 * wins / n}
            for name, (wins, n) in counts.items() if n}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the public tables and cohort scorecard.")
    parser.add_argument("--headline", action="store_true", help="Print one M score per model.")
    args = parser.parse_args()
    historical = scorecard()
    pooled = publication_scores(historical)
    if args.check:
        if historical != json.loads((HERE / "scorecard.json").read_bytes()):
            raise SystemExit("Historical scorecard differs from the ledger.")
        readme = (HERE.parent / "README.md").read_text()
        section = readme.split("## M benchmark scores", 1)[1].split("\n## ", 1)[0]
        table = [line for line in section.splitlines() if line.startswith("| ")][1:]
        expected = [f"| {model} | **{row['percent']:g}%** | {row['successes']}/{row['scored']} |"
                    for model, row in pooled.items()]
        if table != expected:
            raise SystemExit("Headline scores differ from the session ledgers.")
        method = (HERE.parent / "docs/method.md").read_text().splitlines()
        if any(row not in method for row in matched_rows()):
            raise SystemExit("Matched comparison differs from the session ledgers.")
    print(json.dumps(pooled if args.headline else historical, indent=2))
