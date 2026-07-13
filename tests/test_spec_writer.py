"""Tests for sector-aware spec generation, especially that restaurant/retail/
local_service get their own emphasis template instead of silently falling
back to the sector-agnostic spec_template.md (which has no bullet lines)."""

from __future__ import annotations

import os
import tempfile
import unittest

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.spec_writer import _sector_emphasis_notes, generate_spec  # noqa: E402
from business_to_spec.storage import create_project, outputs_dir, read_text  # noqa: E402


class TestSectorEmphasisNotes(unittest.TestCase):
    def test_every_sector_has_non_empty_emphasis_notes(self):
        for sector in ("cafe", "restaurant", "retail", "local_service"):
            notes = _sector_emphasis_notes(sector)
            self.assertTrue(notes, msg=f"sector={sector} has no emphasis notes")


class TestGenerateSpecSectorParity(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def _generate_and_read(self, reference: str, business_type: str, template: str) -> str:
        project = create_project(reference, business_type)
        generate_spec(project.project_id, template=template)
        return read_text(outputs_dir(project.project_id) / "spec.md")

    def test_restaurant_spec_includes_sector_emphasis(self):
        spec = self._generate_and_read("Test Bistro", "restaurant", "restaurant")
        self.assertIn("Sector emphasis", spec)
        self.assertIn("kitchen ticket times", spec)

    def test_retail_spec_includes_sector_emphasis(self):
        spec = self._generate_and_read("Test Boutique", "retail", "retail")
        self.assertIn("Sector emphasis", spec)
        self.assertIn("basket role", spec.lower())

    def test_local_service_spec_includes_sector_emphasis(self):
        spec = self._generate_and_read("Test Cleaning Co", "local-service", "local_service")
        self.assertIn("Sector emphasis", spec)
        self.assertIn("booking lead time", spec)

    def test_cafe_spec_still_includes_sector_emphasis(self):
        spec = self._generate_and_read("Test Cafe", "cafe", "cafe")
        self.assertIn("Sector emphasis", spec)
        self.assertIn("espresso station", spec)


if __name__ == "__main__":
    unittest.main()
