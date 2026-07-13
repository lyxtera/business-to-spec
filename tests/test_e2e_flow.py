"""End-to-end integration test using cafe fixtures."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from _plugin_loader import load_plugin

plugin = load_plugin()

from business_to_spec.tools import (  # noqa: E402
    build_offer_map,
    build_service_blueprint,
    estimate_unit_economics,
    export_project,
    extract_menu,
    generate_spec,
    init_project,
    mine_reviews,
    validate_claims,
)

FIXTURES = Path(__file__).parent / "fixtures"


class TestEndToEndFlow(unittest.TestCase):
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

    def test_standard_cafe_spec_flow(self):
        init_result = json.loads(
            init_project(
                {
                    "reference_business": "Example Breakfast Cafe",
                    "business_type": "breakfast-cafe",
                    "reference_location": "Seminyak, Bali",
                    "target_location": "Canggu, Bali",
                    "depth": "standard",
                }
            )
        )
        self.assertTrue(init_result["success"])
        project_id = init_result["project_id"]

        menu_text = (FIXTURES / "cafe_menu_text.txt").read_text(encoding="utf-8")
        menu_result = json.loads(
            extract_menu({"project_id": project_id, "text": menu_text, "currency_hint": "IDR"})
        )
        self.assertTrue(menu_result["success"])
        self.assertGreaterEqual(len(menu_result["menu_items"]), 5)

        reviews = json.loads((FIXTURES / "cafe_reviews.json").read_text(encoding="utf-8"))
        review_result = json.loads(mine_reviews({"project_id": project_id, "reviews": reviews}))
        self.assertTrue(review_result["success"])

        for handler in (build_offer_map, build_service_blueprint, estimate_unit_economics):
            result = json.loads(handler({"project_id": project_id}))
            self.assertTrue(result["success"], msg=handler.__name__)

        spec_result = json.loads(generate_spec({"project_id": project_id, "template": "cafe"}))
        self.assertTrue(spec_result["success"])
        self.assertTrue(Path(spec_result["spec_path"]).exists())

        validation = json.loads(validate_claims({"project_id": project_id}))
        self.assertTrue(validation["success"])

        export_result = json.loads(export_project({"project_id": project_id}))
        self.assertTrue(export_result["success"])
        for path in export_result["exported"].values():
            self.assertTrue(Path(path).exists(), msg=path)


if __name__ == "__main__":
    unittest.main()
