import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import panel
from run import prepare_packet, world
from b720 import prompts


class RepeatedWorld(unittest.TestCase):
    def test_two_fresh_sessions_share_physics_but_change_wording(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = None
            for view in ("material", "neural"):
                path = Path(tmp) / view
                path.mkdir()
                packet = prepare_packet(path, "B", 101, repeat_view=view)
                initial = panel.repeat_prompt(prompts, view)
                self.assertIn("36000 active wall seconds", initial)
                self.assertIn("1000000 known returned generated tokens", initial)
                self.assertIn((packet / "public/RULES.md").read_text(), initial)
                self.assertEqual(initial.startswith("You are studying"), view == "neural")
                w = world.World(packet)
                self.assertEqual((w.cash, w.shots), (5200, 0))
                if previous:
                    self.assertEqual((w.material, w.targets, w.environments), previous)
                previous = (w.material, w.targets, w.environments)

    def test_fixed_packet_loads_only_physics(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, target = Path(tmp) / "one", Path(tmp) / "two"
            src.mkdir()
            target.mkdir()
            old = prepare_packet(src, "B", 101)
            (old / "public/RULES.md").write_text("untrusted")
            with self.assertRaises(ValueError):
                prepare_packet(target, "C", None, packet_dir=old)
            new = prepare_packet(target, "B", None, packet_dir=old, repeat_view="material")
            self.assertEqual((new / "public/RULES.md").read_bytes(), panel.rules("material").read_bytes())
            self.assertEqual({p.name for p in (new / "judge").iterdir()},
                             {"material.json", "environments.json", "targets.json"})
            for path in (new / "judge").iterdir():
                self.assertEqual(path.read_bytes(), (old / "judge" / path.name).read_bytes())

    def test_invalid_repeat_contracts_rejected_before_launch(self):
        for flags in ([], ["--public-example"], ["--seed", "3", "--seconds", "36001"],
                      ["--seed", "3", "--family", "C"], ["--seed", "3", "--condition", "F"]):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as tmp:
                run = Path(tmp) / "run"
                proc = subprocess.run([sys.executable, str(ROOT / "host/run.py"), "run", str(run),
                                       "--model", "fixture", "--provider", "gemini", "--repeat-view",
                                       "neural", *flags], capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(run.exists())
