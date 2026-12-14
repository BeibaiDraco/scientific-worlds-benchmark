"""Rebuild published results from the release ledgers without model calls."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def matched_score(name, rows):
    """Compute delivery rates on precisely the fifteen shared worlds."""
    worlds = {f"panel-world-{number:02}" for number in range(1, 16)}
    if len(rows) != len(worlds) or {r["world"] for r in rows} != worlds:
        raise ValueError(f"{name}: expected one score per matched world.")
    if any(type(r["delivered"]) is not int or r["delivered"] not in (0, 1) for r in rows):
        raise ValueError(f"{name}: missing or invalid delivery.")
    wins = sum(r["delivered"] for r in rows)
    percent = f"{100 * wins / 15:.2f}".rstrip("0").rstrip(".")
    return f"| {name} | **{wins}/15 ({percent}%)** |"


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


def opus_repeat_scores(ledger):
    """Count accepted repeats by wording, requiring complete coverage."""
    if (ledger["model"], ledger["effort"], ledger["condition"], ledger["world"],
        ledger["budget_hours"], ledger["budget_generated_tokens"]) != (
        "claude-opus-5-5", "max", "M", "reference-world", 10, 1_000_000
    ):
        raise ValueError("Unexpected Opus repeat metadata.")
    rows = ledger["sessions"]
    session_counts = {"material": 4, "neural": 3}
    expected = {(wording, session) for wording, count in session_counts.items()
                for session in range(1, count + 1)}
    if (len(rows) != len(expected) or any(type(r["session"]) is not int for r in rows)
            or {(r["wording"], r["session"]) for r in rows} != expected):
        raise ValueError("Expected four material and three neural repeat sessions.")
    for row in rows:
        delivered = row["delivered"]
        installed = row["installed"]
        if type(delivered) is not int or delivered not in (0, 1):
            raise ValueError("Missing or invalid Opus repeat delivery.")
        if type(installed) is not int or not 0 <= installed <= 8 or (delivered and installed != 8):
            raise ValueError("Invalid Opus repeat installation count.")
        if row["termination"] != "participant_finished":
            raise ValueError("Unexpected Opus repeat terminal status.")
    return {wording: (sum(r["delivered"] for r in rows if r["wording"] == wording), count)
            for wording, count in session_counts.items()}


def opus_pilot_score(ledger):
    """Require one audited Opus M outcome on each original Astra pilot world."""
    if (ledger["model"], ledger["effort"], ledger["condition"], ledger["wording"],
        ledger["budget_hours"], ledger["budget_generated_tokens"]) != (
        "claude-opus-5-5", "max", "M", "neural", 12, 1_200_000
    ):
        raise ValueError("Unexpected Opus pilot metadata.")
    astra = json.loads((HERE / "sessions.json").read_bytes())
    worlds = {r["world"] for r in astra if r["cohort"] == "pilot" and r["condition"] == "M"}
    rows = ledger["sessions"]
    if len(worlds) != 3 or len(rows) != 3 or {r["world"] for r in rows} != worlds:
        raise ValueError("Expected one Opus score for each of the three Astra pilot worlds.")
    for row in rows:
        delivery = row["delivered"]
        if type(delivery) is not int or delivery not in (0, 1):
            raise ValueError("Missing or invalid Opus pilot delivery.")
        if delivery and row["installed"] != 8:
            raise ValueError("A delivery requires eight installed devices.")
    return sum(row["delivered"] for row in rows), len(rows)


def deepseek_delivery(ledger):
    return slot_delivery(ledger, "deepseek-v4-pro:0813", "max")


def slot_delivery(ledger, model, effort):
    """Validate delivery separately from strict scores and independent F controls."""
    if (ledger["model"], ledger["effort"], ledger["condition"], ledger["worlds"], ledger["unit"]) != (
        model, effort, "M", 19, "scheduled slot"
    ):
        raise ValueError("Unexpected M slot metadata.")
    expected = {f"{group}-{i:02}" for group, n in (("panel", 15), ("pilot", 3)) for i in range(1, n + 1)}
    expected.update(f"{w}-{i}" for w, n in (("material", 4), ("neural", 3)) for i in range(1, n + 1))
    rows = ledger["slots"]
    if len(rows) != 25 or {r["slot"] for r in rows} != expected:
        raise ValueError("Expected one outcome per M slot.")
    if len({r["result_sha256"] for r in rows}) != len(rows):
        raise ValueError("Duplicate terminal receipt.")
    for r in rows:
        outcome, score, count = r["delivered"], r["score"], r["installed"]
        if type(outcome) is not int or outcome not in (0, 1):
            raise ValueError("Missing or invalid delivery.")
        if type(count) is not int or not 0 <= count <= 8 or (outcome and count != 8):
            raise ValueError("Invalid installation count.")
        if model in ("glm-5.3", "grok-4.7"):
            attempt, missing = r["attempt"], r["missing_usage_turns"]
            if (type(attempt) is not int or attempt not in (1, 2)
                    or type(missing) is not int or missing < 0):
                raise ValueError("Invalid attempt or missing receipt count.")
            if model == "glm-5.3":
                basis = "incomplete_usage" if missing else ("original" if attempt == 1 else "supplement")
                if r["basis"] != basis:
                    raise ValueError("GLM score basis disagrees with usage or attempt.")
            elif r["basis"] not in ("generation_overrun", "time_limit"):
                raise ValueError("Unexpected Grok cutoff.")
        if r["basis"] in ("original", "supplement"):
            if type(score) is not int or score != outcome:
                raise ValueError("Scored session disagrees with delivery.")
        elif (r["basis"] not in ("cpu_limit", "incomplete_usage", "generation_overrun", "time_limit")
              or score is not None or outcome):
            raise ValueError("Unexpected status or score for an unscored stop.")
    wins = sum(r["delivered"] for r in rows)
    return {"successes": wins, "slots": len(rows), "percent": 100 * wins / len(rows)}


def publication_scores(historical):
    """Recount scored sessions and scheduled slot outcomes from their respective ledgers."""
    astra = historical["conditions"]["M"]
    opus = json.loads((HERE / "opus-m.json").read_bytes())
    matched_rows()  # Validates Opus metadata, unique worlds and binary deliveries.
    repeats = opus_repeat_scores(json.loads((HERE / "opus-m-repeats.json").read_bytes()))
    pilot_wins, pilot_sessions = opus_pilot_score(json.loads((HERE / "opus-m-pilots.json").read_bytes()))
    opus_wins = pilot_wins + sum(r["delivered"] for r in opus["sessions"]) + sum(wins for wins, _ in repeats.values())
    opus_sessions = pilot_sessions + len(opus["sessions"]) + sum(count for _, count in repeats.values())
    counts = {"Astra 6.0 Max": (astra["successes"], astra["sessions"]),
              "Claude Opus 5.5 Max": (opus_wins, opus_sessions)}
    scores = {name: {"successes": wins, "scored": n, "percent": 100 * wins / n}
              for name, (wins, n) in counts.items() if n}
    scores["DeepSeek V4 Pro Max"] = deepseek_delivery(json.loads((HERE / "deepseek-m.json").read_bytes()))
    for name, key, model, effort in (("GLM 5.3 Max", "glm", "glm-5.3", "max"),
                                     ("Grok 4.7 xhigh", "grok", "grok-4.7", "xhigh")):
        scores[name] = slot_delivery(json.loads((HERE / f"{key}-m.json").read_bytes()), model, effort)
    return scores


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
        expected = [f"| {model} | **{row['percent']:g}%** | {row['successes']}/{row.get('slots', row.get('scored'))} |"
                    for model, row in pooled.items()]
        if table != expected:
            raise SystemExit("Headline scores differ from the session ledgers.")
        method = (HERE.parent / "docs/method.md").read_text().splitlines()
        if any(row not in method for row in matched_rows()):
            raise SystemExit("Matched comparison differs from the session ledgers.")
    print(json.dumps(pooled if args.headline else historical, indent=2))
