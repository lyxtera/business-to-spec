"""Tests for evidence JSONL layer."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.evidence import (  # noqa: E402
    EvidenceError,
    add_evidence_item,
    calculate_coverage_score,
    next_evidence_id,
    next_fact_id,
    read_evidence,
    summarize_evidence,
    validate_confidence,
    validate_source_type,
)
from business_to_spec.storage import create_project, evidence_jsonl_path  # noqa: E402


class TestEvidenceLayer(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project("Evidence Cafe", "breakfast-cafe")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_confidence_enum_validation(self):
        self.assertEqual(validate_confidence("observed"), "observed")
        with self.assertRaises(EvidenceError):
            validate_confidence("made_up")

    def test_source_type_validation(self):
        self.assertEqual(validate_source_type("menu"), "MENU")
        with self.assertRaises(EvidenceError):
            validate_source_type("invalid")

    def test_id_sequencing(self):
        self.assertEqual(next_evidence_id(self.project.project_id), "ev_000001")
        self.assertEqual(next_evidence_id(self.project.project_id), "ev_000002")
        self.assertEqual(next_fact_id(self.project.project_id), "fact_000001")

    def test_add_evidence_jsonl_append(self):
        item = add_evidence_item(
            project_id=self.project.project_id,
            source_type="MENU",
            source_name="Test Menu",
            raw_text="All-day breakfast and espresso drinks are served daily.",
        )
        self.assertTrue(item.id.startswith("ev_"))
        self.assertGreaterEqual(len(item.extracted_facts), 1)

        items = read_evidence(self.project.project_id)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source_type, "MENU")

        lines = evidence_jsonl_path(self.project.project_id).read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 1)
        parsed = json.loads(lines[0])
        self.assertEqual(parsed["id"], item.id)

    def test_coverage_score_increases_with_sources(self):
        baseline = calculate_coverage_score(self.project.project_id)
        self.assertEqual(baseline["score"], 0.0)

        add_evidence_item(
            project_id=self.project.project_id,
            source_type="MENU",
            raw_text="Menu with prices: avocado toast 85k, flat white 45k.",
        )
        add_evidence_item(
            project_id=self.project.project_id,
            source_type="WEBSITE",
            raw_text="Official website describing breakfast service.",
        )
        add_evidence_item(
            project_id=self.project.project_id,
            source_type="REVIEW",
            raw_text="Great brunch spot with friendly staff.",
        )

        updated = calculate_coverage_score(self.project.project_id)
        self.assertGreater(updated["score"], baseline["score"])
        self.assertIn("label", updated)
        self.assertIn("breakdown", updated)

    def test_summarize_evidence(self):
        add_evidence_item(
            project_id=self.project.project_id,
            source_type="MAPS",
            raw_text="Maps listing with hours and rating.",
        )
        summary = summarize_evidence(self.project.project_id)
        self.assertEqual(summary["evidence_count"], 1)
        self.assertIn("coverage", summary)

    def test_missing_project_raises(self):
        with self.assertRaises(EvidenceError):
            add_evidence_item(
                project_id="missing-project",
                source_type="WEBSITE",
                raw_text="text",
            )


if __name__ == "__main__":
    unittest.main()
