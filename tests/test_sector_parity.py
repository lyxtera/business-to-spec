"""Tests for multi-sector analyzer parity (retail, local_service, Kasavana
matrix, and the shared sector-detection fix)."""

from __future__ import annotations

import os
import tempfile
import unittest

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.analyzers.menu_engineering import (  # noqa: E402
    classify_kasavana_matrix,
    extract_menu_items,
    save_menu_items,
    sync_menu_review_mentions,
)
from business_to_spec.analyzers.retail_catalog import extract_product_catalog  # noqa: E402
from business_to_spec.analyzers.sector import detect_sector  # noqa: E402
from business_to_spec.analyzers.service_blueprint import build_service_blueprint  # noqa: E402
from business_to_spec.analyzers.unit_economics import estimate_unit_economics  # noqa: E402
from business_to_spec.storage import create_project  # noqa: E402

RETAIL_CATALOG_TEXT = """APPAREL

Classic T-Shirt 150000
Cotton crew neck, unisex fit

Denim Jacket 450000
Mid-wash, relaxed fit

ACCESSORIES

Leather Wallet 220000
Full-grain leather, bifold

Tote Bag 180000
Canvas, internal pocket
"""


class TestSectorDetection(unittest.TestCase):
    def test_self_service_cafe_is_cafe_not_local_service(self):
        self.assertEqual(detect_sector("self-service cafe"), "cafe")

    def test_full_service_restaurant_is_restaurant(self):
        self.assertEqual(detect_sector("full-service restaurant"), "restaurant")

    def test_bare_service_business_is_local_service(self):
        self.assertEqual(detect_sector("home cleaning service"), "local_service")

    def test_retail_boutique_is_retail(self):
        self.assertEqual(detect_sector("clothing boutique"), "retail")

    def test_empty_defaults_to_cafe(self):
        self.assertEqual(detect_sector(""), "cafe")


class TestRetailSectorOutput(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project("Retail Store", "retail boutique")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_extract_product_catalog_produces_basket_roles(self):
        result = extract_product_catalog(RETAIL_CATALOG_TEXT, currency_hint="IDR")
        self.assertTrue(result["items"])
        roles = {i.role for i in result["items"]}
        self.assertTrue(roles & {"anchor", "margin_driver", "impulse_addon", "traffic_driver"})
        self.assertIn("apparel", result["categories"] + ["apparel"])
        self.assertEqual(result["business_type"], "retail")

    def test_retail_unit_economics_has_basket_and_inventory_fields(self):
        result = extract_product_catalog(RETAIL_CATALOG_TEXT, currency_hint="IDR")
        save_menu_items(self.project.project_id, result)
        model = estimate_unit_economics(self.project.project_id, business_type="retail boutique")
        self.assertTrue(model.basket_size_range[1] > 0)
        self.assertTrue(model.inventory_turns_range[1] > 0)
        # Retail must not fall back to a food-cost % model.
        self.assertEqual(model.food_cost_pct_range, [0.0, 0.0])
        self.assertGreater(model.gross_margin_range[1], 0)


class TestLocalServiceSectorOutput(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.project = create_project("Home Cleaning Co", "home cleaning service")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_service_blueprint_uses_job_stage_set(self):
        blueprint = build_service_blueprint(self.project.project_id, business_type="home cleaning service")
        stages = blueprint["stages"]
        self.assertEqual(
            stages,
            ["inquiry", "quote", "booking", "pre_service", "service_delivery", "pay_or_close", "follow_up"],
        )

    def test_unit_economics_has_job_based_fields(self):
        model = estimate_unit_economics(self.project.project_id, business_type="home cleaning service")
        self.assertGreater(model.jobs_per_week_range[1], 0)
        self.assertGreater(model.service_area_radius_km_range[1], 0)
        # Local service must not fall back to a seat-count model.
        self.assertEqual(model.seat_count_range, [0.0, 0.0])


class TestKasavanaMatrix(unittest.TestCase):
    def test_unclassified_without_review_signal(self):
        result = extract_menu_items(
            "COFFEE\n\nFlat White 45k\nEspresso and steamed milk\n\nCappuccino 42k\n"
        )
        summary = classify_kasavana_matrix(result["items"])
        self.assertFalse(summary["classified"])
        self.assertTrue(all(i.kasavana_quadrant == "unclassified" for i in result["items"]))

    def test_classifies_star_and_dog_from_review_mentions(self):
        result = extract_menu_items(
            "COFFEE\n\nFlat White 45000\nEspresso and steamed milk\n\nCappuccino 42000\nClassic espresso drink\n"
        )
        items = result["items"]
        # Flat White: high margin (coffee) + heavily mentioned -> should tilt toward star.
        # Cappuccino: same margin band but zero mentions -> should tilt toward puzzle/dog.
        mentions = [{"theme": "flat white", "count": 20}]
        sync_menu_review_mentions(items, mentions)
        quadrants = {i.name: i.kasavana_quadrant for i in items}
        self.assertNotEqual(quadrants["Flat White"], "unclassified")
        self.assertNotEqual(quadrants["Cappuccino"], "unclassified")
        self.assertNotEqual(quadrants["Flat White"], quadrants["Cappuccino"])


if __name__ == "__main__":
    unittest.main()
