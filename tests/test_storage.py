"""Tests for project storage layer."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.storage import (  # noqa: E402
    StorageError,
    create_project,
    generate_project_id,
    get_active_project,
    get_project_dir,
    get_projects_root,
    list_projects,
    load_project,
    project_exists,
    slugify,
    validate_project_id,
)


class TestSlugGeneration(unittest.TestCase):
    def test_slugify_basic(self):
        self.assertEqual(
            slugify("Sisterfields Cafe", "Seminyak", "Canggu"),
            "sisterfields-cafe-seminyak-canggu",
        )

    def test_slugify_special_chars(self):
        self.assertEqual(slugify("Joe's Coffee & Tea!"), "joe-s-coffee-tea")

    def test_generate_project_id(self):
        pid = generate_project_id("Example Breakfast Cafe", "Seminyak, Bali", "Canggu, Bali")
        self.assertIn("example-breakfast-cafe", pid)


class TestProjectStorage(unittest.TestCase):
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

    def test_init_project_creates_files(self):
        project = create_project(
            reference_business="Example Breakfast Cafe",
            business_type="breakfast-cafe",
            reference_location="Seminyak, Bali",
            target_location="Canggu, Bali",
            reference_urls=["https://example.com"],
            depth="standard",
        )
        root = get_project_dir(project.project_id)
        self.assertTrue(root.is_dir())
        self.assertTrue((root / "project.json").is_file())
        self.assertTrue((root / "outputs").is_dir())

        data = json.loads((root / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(data["reference_business"], "Example Breakfast Cafe")
        self.assertEqual(data["business_type"], "breakfast-cafe")
        self.assertTrue(data["active"])

    def test_duplicate_project_raises(self):
        create_project("Dup Cafe", "cafe")
        with self.assertRaises(StorageError):
            create_project("Dup Cafe", "cafe")

    def test_load_missing_project(self):
        with self.assertRaises(StorageError):
            load_project("does-not-exist")

    def test_active_project_tracking(self):
        p1 = create_project("Cafe A", "cafe", reference_location="A")
        p2 = create_project("Cafe B", "cafe", reference_location="B")
        active = get_active_project()
        self.assertIsNotNone(active)
        self.assertEqual(active.project_id, p2.project_id)
        reloaded = load_project(p1.project_id)
        self.assertFalse(reloaded.active)

    def test_list_projects(self):
        create_project("One", "cafe")
        create_project("Two", "cafe", reference_location="x")
        names = {p.reference_business for p in list_projects()}
        self.assertEqual(names, {"One", "Two"})

    def test_project_exists(self):
        project = create_project("Exists", "cafe")
        self.assertTrue(project_exists(project.project_id))
        self.assertFalse(project_exists("missing"))

    def test_project_id_rejects_path_traversal(self):
        malicious_ids = [
            "../../etc/passwd",
            "..",
            "/etc/passwd",
            "a/b",
            "a\\b",
            ".hidden",
            "",
            "with space",
            "UPPERCASE",
            "trailing-.",
        ]
        for bad_id in malicious_ids:
            with self.assertRaises(StorageError, msg=bad_id):
                validate_project_id(bad_id)
            with self.assertRaises(StorageError, msg=bad_id):
                get_project_dir(bad_id)

    def test_get_project_dir_stays_inside_projects_root(self):
        safe_dir = get_project_dir("a-safe-slug")
        root = get_projects_root().resolve()
        self.assertEqual(safe_dir.resolve().parent, root)


if __name__ == "__main__":
    unittest.main()
