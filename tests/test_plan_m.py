import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from plan_m import build_plan


class EvaluationPlans(unittest.TestCase):
    def test_public_panel_is_balanced_and_all_seeds_are_fresh(self):
        p = build_plan(20, 1)
        self.assertEqual((p["planned_sessions"], p["distinct_worlds"], p["aggregate_session_hours"],
                          p["aggregate_generated_token_ceiling"]), (20, 20, 240, 24_000_000))
        self.assertEqual(Counter(s["family"] for s in p["slots"]), {"B": 7, "S": 7, "C": 6})
        self.assertEqual(p["slots"][0]["family"], "B")
        self.assertEqual(len({s["id"] for s in p["slots"]}), 20)
        seeds = {s["arguments"][-1] for s in p["slots"]}
        self.assertEqual(len(seeds), 20)
        self.assertNotIn("101", seeds)

    def test_reference_reservations_cannot_be_launched_as_fresh_worlds(self):
        p = build_plan(20, 2, 5)
        self.assertEqual((p["max_concurrent_sessions"], p["distinct_worlds"], p["aggregate_session_hours"],
                          p["aggregate_generated_token_ceiling"]), (2, 16, 230, 23_000_000))
        reference, fresh = p["slots"][:5], p["slots"][5:]
        self.assertEqual({s["world"] for s in reference}, {"reference-world"})
        self.assertEqual(Counter(s["wording"] for s in reference), {"neural": 3, "material": 2})
        self.assertTrue(all(s["runner"] == "organizer-reference" and "arguments" not in s for s in reference))
        self.assertEqual(Counter(s["family"] for s in fresh), {"B": 5, "S": 5, "C": 5})
        self.assertTrue(all(s["runner"] == "public" for s in fresh))

    def test_smaller_pilot_and_invalid_concurrency(self):
        self.assertEqual(build_plan(1, 1)["planned_sessions"], 1)
        for args in [(0, 1, 0), (2, 3, 0), (2, 0, 0), (2, 1, -1), (2, 1, 3)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                build_plan(*args)

    def test_cli_writes_an_exclusive_private_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            argv = [sys.executable, str(ROOT / "examples/plan_m.py"), str(path), "--sessions", "1"]
            result = subprocess.run(argv, check=True, capture_output=True, text=True)
            original = path.read_bytes()
            self.assertNotIn(json.loads(original)["slots"][0]["arguments"][-1], result.stdout)
            self.assertEqual(os.stat(path).st_mode & 0o077, 0)
            self.assertNotEqual(subprocess.run(argv, capture_output=True).returncode, 0)
            self.assertEqual(path.read_bytes(), original)
