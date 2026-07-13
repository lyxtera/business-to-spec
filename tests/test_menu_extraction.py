"""Tests for menu extraction analyzer."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.menu_engineering import extract_menu_items, save_menu_items  # noqa: E402
from business_to_spec.storage import create_project, normalized_dir  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


class TestMenuExtraction(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project("Menu Cafe", "breakfast-cafe")
        self.menu_text = (FIXTURES / "cafe_menu_text.txt").read_text(encoding="utf-8")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_menu_price_extraction(self):
        result = extract_menu_items(self.menu_text, currency_hint="IDR", business_type="breakfast-cafe")
        self.assertGreaterEqual(len(result["items"]), 5)
        prices = [i.price for i in result["items"] if i.price > 0]
        self.assertTrue(any(p >= 30000 for p in prices))
        self.assertIn("coffee", result["categories"])

    def test_save_menu_items(self):
        result = extract_menu_items(self.menu_text, currency_hint="IDR")
        path = save_menu_items(self.project.project_id, result)
        self.assertTrue(path.exists())
        saved = json.loads((normalized_dir(self.project.project_id) / "menu_items.json").read_text())
        self.assertGreaterEqual(len(saved["items"]), 5)


if __name__ == "__main__":
    unittest.main()
