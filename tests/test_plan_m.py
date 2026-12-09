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
    def test_default_matches_the_study_design_with_new_instances(self):
        p = build_plan()
        self.assertEqual((p["planned_sessions"], p["distinct_worlds"], p["aggregate_session_hours"],
                          p["aggregate_generated_token_ceiling"]), (25, 19, 286, 28_600_000))
        slots = p["slots"]
        self.assertEqual(Counter(s["group"] for s in slots), {"repeat": 7, "panel": 15, "pilot": 3})
        self.assertEqual(Counter(s["family"] for s in slots), {"B": 13, "S": 6, "C": 6})
        self.assertEqual(Counter(s["wording"] for s in slots[:7]), {"material": 4, "neural": 3})
        self.assertEqual(Counter(s["family"] for s in slots[7:22]), {"B": 5, "S": 5, "C": 5})
        self.assertEqual([s["family"] for s in slots[22:]], list("SBC"))
        self.assertEqual(len({s["label"] for s in slots}), 25)
        self.assertEqual(len({s["arguments"][-1] for s in slots[:7]}), 1)
        seeds = {s["arguments"][-1] for s in slots}
        self.assertEqual(len(seeds), 19)
        self.assertNotIn("101", seeds)
        self.assertTrue(seeds.isdisjoint(s["arguments"][-1] for s in build_plan()["slots"]))
        for s in slots:
            self.assertEqual(s["runner"], "public")
            if s["group"] == "repeat":
                self.assertEqual(s["arguments"][4:6], ["--repeat-view", s["wording"]])
                self.assertEqual((s["family"], s["wall_seconds"], s["generated_tokens"]), ("B", 36000, 1000000))
            else:
                self.assertNotIn("--repeat-view", s["arguments"])
                self.assertEqual((s["wording"], s["wall_seconds"], s["generated_tokens"]), ("neural", 43200, 1200000))

    def test_all_fresh_option_retains_the_previous_design(self):
        p = build_plan(repeats=0)
        self.assertEqual((p["planned_sessions"], p["distinct_worlds"], p["aggregate_session_hours"],
                          p["aggregate_generated_token_ceiling"]), (25, 25, 300, 30_000_000))
        self.assertEqual(Counter(s["family"] for s in p["slots"]), {"B": 9, "S": 8, "C": 8})
        self.assertEqual(p["slots"][0]["family"], "B")
        self.assertEqual(len({s["id"] for s in p["slots"]}), 25)
        seeds = {s["arguments"][-1] for s in p["slots"]}
        self.assertEqual(len(seeds), 25)
        self.assertNotIn("101", seeds)

    def test_reference_reservations_cannot_be_launched_as_fresh_worlds(self):
        p = build_plan(parallel=2, repeats=7)
        self.assertEqual((p["max_concurrent_sessions"], p["distinct_worlds"], p["aggregate_session_hours"],
                          p["aggregate_generated_token_ceiling"]), (2, 19, 286, 28_600_000))
        reference, fresh = p["slots"][:7], p["slots"][7:]
        self.assertEqual({s["world"] for s in reference}, {"reference-world"})
        self.assertEqual(Counter(s["wording"] for s in reference), {"neural": 3, "material": 4})
        self.assertTrue(all(s["runner"] == "organizer-reference" and "arguments" not in s for s in reference))
        self.assertEqual(Counter(s["family"] for s in fresh), {"B": 6, "S": 6, "C": 6})
        self.assertTrue(all(s["runner"] == "public" for s in fresh))

    def test_custom_count_keeps_the_previous_reference_schedule(self):
        p = build_plan(20, 2, 5)
        self.assertEqual((len(p["slots"]), p["distinct_worlds"], p["aggregate_session_hours"],
                          p["aggregate_generated_token_ceiling"]), (20, 16, 230, 23_000_000))
        self.assertEqual([s["wording"] for s in p["slots"][:5]], ["neural", "material"] * 2 + ["neural"])

    def test_smaller_pilot_and_invalid_concurrency(self):
        self.assertEqual(build_plan(1, 1)["planned_sessions"], 1)
        for args in [(0, 1, 0), (2, 3, 0), (2, 0, 0), (2, 1, -1), (2, 1, 3)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                build_plan(*args)

    def test_cli_accepts_a_smaller_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pilot.json"
            subprocess.run([sys.executable, str(ROOT / "examples/plan_m.py"), str(path),
                            "--sessions", "3", "--parallel", "2"], check=True, capture_output=True)
            plan = json.loads(path.read_bytes())
            self.assertEqual((plan["planned_sessions"], len(plan["slots"]), plan["max_concurrent_sessions"]),
                             (3, 3, 2))

    def test_cli_writes_an_exclusive_private_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            argv = [sys.executable, str(ROOT / "examples/plan_m.py"), str(path)]
            result = subprocess.run(argv, check=True, capture_output=True, text=True)
            original = path.read_bytes()
            plan = json.loads(original)
            self.assertEqual((plan["planned_sessions"], len(plan["slots"]), plan["max_concurrent_sessions"]),
                             (25, 25, 1))
            for slot in plan["slots"]:
                self.assertNotIn(slot["arguments"][-1], result.stdout)
            self.assertEqual(os.stat(path).st_mode & 0o077, 0)
            self.assertNotEqual(subprocess.run(argv, capture_output=True).returncode, 0)
            self.assertEqual(path.read_bytes(), original)
