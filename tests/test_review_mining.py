"""Tests for review mining analyzer."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.review_mining import mine_reviews  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


class TestReviewMining(unittest.TestCase):
    def test_review_theme_mining(self):
        reviews = json.loads((FIXTURES / "cafe_reviews.json").read_text(encoding="utf-8"))
        result = mine_reviews(reviews, business_type="breakfast-cafe")
        self.assertEqual(result["review_count"], 4)
        theme_names = {t["theme"] for t in result["themes"]}
        self.assertTrue(theme_names & {"coffee_quality", "food_quality", "service_speed", "ambience"})
        occasions = {o["theme"] for o in result["customer_occasions"]}
        self.assertTrue(occasions & {"weekend brunch", "remote work coffee"})


if __name__ == "__main__":
    unittest.main()
