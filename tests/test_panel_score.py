import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evidence"))
from report import matched_score


class MatchedScore(unittest.TestCase):
    def setUp(self):
        self.rows = [{"world": f"{family}{i}", "delivered": 0}
                     for family in "SBC" for i in range(1, 6)]

    def test_duplicate_cannot_replace_missing_world(self):
        self.rows[-1] = self.rows[0]
        with self.assertRaises(ValueError):
            matched_score("example", self.rows)

    def test_unresolved_is_not_a_zero(self):
        self.rows[0]["delivered"] = None
        with self.assertRaises(ValueError):
            matched_score("example", self.rows)

    def test_delivery_changes_its_family_and_total(self):
        self.rows[0]["delivered"] = 1
        self.assertEqual(matched_score("example", self.rows),
                         "| example | 1/5 | 0/5 | 0/5 | **1/15 (6.67%)** |")
