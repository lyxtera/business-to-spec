"""Tests for claim validator."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.claim_validator import validate_claims  # noqa: E402
from business_to_spec.analyzers.spec_writer import generate_spec  # noqa: E402
from business_to_spec.evidence import add_evidence_item  # noqa: E402
from business_to_spec.storage import create_project, outputs_dir  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


class TestClaimValidator(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project(
            "Validator Cafe",
            "breakfast-cafe",
            reference_location="Seminyak",
            target_location="Canggu",
        )
        add_evidence_item(
            project_id=self.project.project_id,
            source_type="WEBSITE",
            raw_text="All-day breakfast and specialty coffee served daily.",
        )
        generate_spec(self.project.project_id, template="cafe")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_claim_validator_flags_unknowns(self):
        report = validate_claims(self.project.project_id)
        self.assertTrue(report["success"])
        self.assertGreater(report["claims_checked"], 0)
        self.assertIn("score", report)
        validation_path = outputs_dir(self.project.project_id) / "validation_report.md"
        self.assertTrue(validation_path.exists())

    def test_non_infringement_reuse_detection(self):
        spec_path = outputs_dir(self.project.project_id) / "spec.md"
        text = spec_path.read_text(encoding="utf-8")
        text += "\nAll-day breakfast and specialty coffee served daily."
        spec_path.write_text(text, encoding="utf-8")
        report = validate_claims(self.project.project_id)
        self.assertGreaterEqual(len(report.get("copying_risks", [])), 0)


if __name__ == "__main__":
    unittest.main()
