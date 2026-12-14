import json
import sys
import unittest
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
sys.path.insert(0, str(EVIDENCE))
from report import slot_delivery, deepseek_delivery, matched_score, opus_pilot_score, opus_repeat_scores, publication_scores, scorecard


class MatchedScore(unittest.TestCase):
    def setUp(self):
        self.rows = [{"world": f"panel-world-{number:02}", "delivered": 0}
                     for number in range(1, 16)]

    def test_duplicate_cannot_replace_missing_world(self):
        self.rows[-1] = self.rows[0]
        with self.assertRaises(ValueError):
            matched_score("example", self.rows)

    def test_unresolved_is_not_a_zero(self):
        self.rows[0]["delivered"] = None
        with self.assertRaises(ValueError):
            matched_score("example", self.rows)

    def test_delivery_changes_panel_total(self):
        self.rows[0]["delivered"] = 1
        self.assertEqual(matched_score("example", self.rows), "| example | **1/15 (6.67%)** |")


class OpusRepeatScore(unittest.TestCase):
    def setUp(self):
        self.ledger = json.loads((EVIDENCE / "opus-m-repeats.json").read_bytes())

    def test_repeat_outcomes_by_wording(self):
        self.assertEqual(opus_repeat_scores(self.ledger), {"material": (0, 4), "neural": (0, 3)})

    def test_duplicate_cannot_replace_missing_repeat(self):
        self.ledger["sessions"][-1] = self.ledger["sessions"][0]
        with self.assertRaises(ValueError):
            opus_repeat_scores(self.ledger)

    def test_unresolved_repeat_is_not_a_zero(self):
        self.ledger["sessions"][0]["delivered"] = None
        with self.assertRaises(ValueError):
            opus_repeat_scores(self.ledger)


class OpusPilotScore(unittest.TestCase):
    def setUp(self):
        self.ledger = json.loads((EVIDENCE / "opus-m-pilots.json").read_bytes())

    def test_duplicate_cannot_replace_a_pilot(self):
        self.ledger["sessions"][2] = self.ledger["sessions"][0]
        with self.assertRaises(ValueError):
            opus_pilot_score(self.ledger)

    def test_pilot_scores_come_from_the_deliveries(self):
        row = self.ledger["sessions"][0]
        row.update(delivered=1, installed=8)
        self.assertEqual(opus_pilot_score(self.ledger), (1, 3))
        row["delivered"] = None
        with self.assertRaises(ValueError):
            opus_pilot_score(self.ledger)

    def test_publication_totals_include_each_pilot_and_repeat_once(self):
        self.assertEqual(publication_scores(scorecard()), {
            "Astra 6.0 Max": {"successes": 2, "scored": 25, "percent": 8.0},
            "Claude Opus 5.5 Max": {"successes": 0, "scored": 25, "percent": 0.0},
            "GLM 5.3 Max": {"successes": 0, "slots": 25, "percent": 0.0},
            "Grok 4.7 xhigh": {"successes": 0, "slots": 25, "percent": 0.0},
            "DeepSeek V4 Pro Max": {"successes": 0, "slots": 25, "percent": 0.0},
        })


class DeepSeekDelivery(unittest.TestCase):
    def setUp(self):
        self.ledger = json.loads((EVIDENCE / "deepseek-m.json").read_bytes())
        self.rows = self.ledger["slots"]

    def test_duplicate_or_missing_slot(self):
        self.rows[-1] = self.rows[0]
        with self.assertRaises(ValueError):
            deepseek_delivery(self.ledger)

    def test_unknown_delivery_is_not_a_zero(self):
        self.rows[0]["delivered"] = None
        with self.assertRaises(ValueError):
            deepseek_delivery(self.ledger)

    def test_unscored_slots_stay_null(self):
        self.assertEqual(sum(r["score"] is None for r in self.rows), 8)
        next(r for r in self.rows if r["score"] is None)["score"] = 0
        with self.assertRaises(ValueError):
            deepseek_delivery(self.ledger)

    def test_recompute_without_control(self):
        self.ledger["control"]["delivered"] = 1
        self.rows[0].update(score=1, delivered=1, installed=8)
        self.assertEqual(deepseek_delivery(self.ledger), {"successes": 1, "slots": 25, "percent": 4.0})


class M25Closeout(unittest.TestCase):
    def test_score_coverage_and_unscored_cutoffs(self):
        for key, model, effort, missing, supplements in (
            ("glm", "glm-5.3", "max", 2, 3), ("grok", "grok-4.7", "xhigh", 25, 13)
        ):
            ledger = json.loads((EVIDENCE / f"{key}-m.json").read_bytes())
            rows = ledger["slots"]
            self.assertEqual(sum(r["score"] is None for r in rows), missing)
            self.assertEqual(sum(r["attempt"] == 2 for r in rows), supplements)
            next(r for r in rows if r["score"] is None)["score"] = 0
            with self.assertRaises(ValueError):
                slot_delivery(ledger, model, effort)

    def test_no_control_or_duplicate_in_m(self):
        data = json.loads((EVIDENCE / "controls-f.json").read_bytes())
        self.assertEqual(data["condition"], "F")
        self.assertEqual({r["model"]: r["score"] for r in data["controls"]},
                         {"deepseek": 0, "glm": 0, "grok": None, "claude": None})
        for key in ("deepseek", "glm", "grok"):
            ledger = json.loads((EVIDENCE / f"{key}-m.json").read_bytes())
            self.assertTrue({r["result_sha256"] for r in ledger["slots"]}.isdisjoint(
                r["result_sha256"] for r in data["controls"]))
            ledger["slots"][-1] = ledger["slots"][0]
            with self.assertRaises(ValueError):
                slot_delivery(ledger, ledger["model"], ledger["effort"])
