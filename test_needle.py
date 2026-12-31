"""Regression checks for evidence and decisions. No running database required."""

import unittest
from reasoning import interpret
from taxonomy import extract


class ReviewTests(unittest.TestCase):
    def test_negation(self):
        self.assertEqual(extract("Not too small and not itchy."), [])

    def test_mixed_review(self):
        body = "I love the print but it runs small. Sadly I had to return it."
        matches = dict(extract(body))
        self.assertEqual(set(matches), {4, 11, 17, 19})
        for quote in matches.values():
            self.assertIn(quote, body)

    def test_count_once(self):
        self.assertEqual([i for i, _ in extract("Runs small. Runs small.")], [4])

    def check_fit(self, n, yes):
        return interpret(
            dict(id=4, kind="Check", next_test="", metric=""),
            {-1: dict(n=323, yes=255), 4: dict(n=n, yes=yes)},
            {-1: dict(n=5821), 4: dict(n=306)},
            {(4, 5): 5} if n else {},
            "Dresses",
            1095,
        )

    def test_other_reviews_are_the_denominator(self):
        decision = self.check_fit(51, 35)
        self.assertAlmostEqual(
            decision["recommendation_gap_pp"], 100 * (35 / 51 - 220 / 272)
        )
        self.assertAlmostEqual(decision["peer_gap_pp"], 100 * (51 / 323 - 306 / 5821))
        self.assertEqual(decision["opposite_mentions"], 5)
        self.assertIn("Prioritise", decision["headline"])

    def test_missing_comparison(self):
        for n, yes in [(0, 0), (323, 255)]:
            self.assertIsNone(self.check_fit(n, yes)["recommendation_gap_pp"])
        self.assertIn("individual cases", self.check_fit(12, 1)["headline"])
