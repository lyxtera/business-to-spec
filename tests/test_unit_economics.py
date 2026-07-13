"""Tests for unit economics analyzer."""

from __future__ import annotations

import os
import tempfile
import unittest

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.menu_engineering import extract_menu_items, save_menu_items  # noqa: E402
from business_to_spec.analyzers.unit_economics import estimate_unit_economics  # noqa: E402
from business_to_spec.storage import analysis_dir, create_project  # noqa: E402
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


class TestUnitEconomics(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project("Econ Cafe", "breakfast-cafe")
        menu_text = (FIXTURES / "cafe_menu_text.txt").read_text(encoding="utf-8")
        result = extract_menu_items(menu_text, currency_hint="IDR")
        save_menu_items(self.project.project_id, result)

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_unit_economics_break_even(self):
        model = estimate_unit_economics(self.project.project_id, business_type="breakfast-cafe")
        self.assertEqual(model.currency, "IDR")
        self.assertLess(model.average_ticket_range[0], model.average_ticket_range[1])
        self.assertGreater(model.break_even_daily_sales_range[1], 0)
        self.assertTrue(model.assumptions)
        path = analysis_dir(self.project.project_id) / "unit_economics.json"
        self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
