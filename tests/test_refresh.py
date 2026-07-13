"""Tests for material-change diffing in refresh.py."""

from __future__ import annotations

import os
import tempfile
import unittest

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.menu_engineering import (  # noqa: E402
    extract_menu_items,
    save_menu_items,
)
from business_to_spec.analyzers.competitor_mapping import build_competitor_matrix  # noqa: E402
from business_to_spec.evidence import add_evidence_item  # noqa: E402
from business_to_spec.refresh import compare_snapshots, refresh_project  # noqa: E402
from business_to_spec.storage import create_project  # noqa: E402


class TestRefreshMaterialChanges(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project("Refresh Cafe", "cafe")
        self.project_id = self.project.project_id

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_menu_price_change_above_threshold_is_material(self):
        before = {"menu_prices": {"Latte": 40000.0}, "review_complaints": {}, "competitors": [], "job_signals": []}
        after = {"menu_prices": {"Latte": 46000.0}, "review_complaints": {}, "competitors": [], "job_signals": []}
        diff = compare_snapshots(before, after)
        types = {c["type"] for c in diff["material_changes"]}
        self.assertIn("menu_price_change", types)

    def test_menu_price_change_below_threshold_is_not_material(self):
        before = {"menu_prices": {"Latte": 40000.0}, "review_complaints": {}, "competitors": [], "job_signals": []}
        after = {"menu_prices": {"Latte": 41000.0}, "review_complaints": {}, "competitors": [], "job_signals": []}
        diff = compare_snapshots(before, after)
        types = {c["type"] for c in diff["material_changes"]}
        self.assertNotIn("menu_price_change", types)

    def test_review_complaint_spike_is_material(self):
        before = {"menu_prices": {}, "review_complaints": {"slow_service": 1}, "competitors": [], "job_signals": []}
        after = {"menu_prices": {}, "review_complaints": {"slow_service": 5}, "competitors": [], "job_signals": []}
        diff = compare_snapshots(before, after)
        types = {c["type"] for c in diff["material_changes"]}
        self.assertIn("review_complaint_spike", types)

    def test_new_competitor_entrant_is_material(self):
        before = {"menu_prices": {}, "review_complaints": {}, "competitors": ["Cafe A"], "job_signals": []}
        after = {"menu_prices": {}, "review_complaints": {}, "competitors": ["Cafe A", "Cafe B"], "job_signals": []}
        diff = compare_snapshots(before, after)
        types = {c["type"] for c in diff["material_changes"]}
        self.assertIn("new_competitor_entrant", types)

    def test_new_hiring_signal_is_material(self):
        before = {"menu_prices": {}, "review_complaints": {}, "competitors": [], "job_signals": []}
        after = {"menu_prices": {}, "review_complaints": {}, "competitors": [], "job_signals": ["Barista wanted"]}
        diff = compare_snapshots(before, after)
        types = {c["type"] for c in diff["material_changes"]}
        self.assertIn("new_hiring_signal", types)

    def test_no_changes_is_not_material(self):
        snap = {"menu_prices": {"Latte": 40000.0}, "review_complaints": {}, "competitors": [], "job_signals": []}
        diff = compare_snapshots(snap, dict(snap))
        self.assertFalse(diff["has_material_changes"])

    def test_refresh_project_end_to_end_detects_menu_price_change(self):
        menu_text = "Latte - IDR 40,000\nCroissant - IDR 25,000\n"
        result = extract_menu_items(menu_text, currency_hint="IDR")
        save_menu_items(self.project_id, result)
        add_evidence_item(self.project_id, source_type="WEBSITE", raw_text="Public menu page with prices.")

        first = refresh_project(self.project_id)
        self.assertFalse(first["has_material_changes"])

        menu_text_v2 = "Latte - IDR 48,000\nCroissant - IDR 25,000\n"
        result_v2 = extract_menu_items(menu_text_v2, currency_hint="IDR")
        save_menu_items(self.project_id, result_v2)

        second = refresh_project(self.project_id)
        types = {c["type"] for c in second["material_changes"]}
        self.assertIn("menu_price_change", types)

    def test_refresh_project_detects_new_competitor(self):
        refresh_project(self.project_id)
        build_competitor_matrix(
            self.project_id,
            competitors=[{"name": "New Cafe", "menu_or_offer_summary": "cafe breakfast"}],
            target_location="Seminyak",
            category="cafe",
        )
        result = refresh_project(self.project_id)
        types = {c["type"] for c in result["material_changes"]}
        self.assertIn("new_competitor_entrant", types)


if __name__ == "__main__":
    unittest.main()
