"""Tests for optional paid-API adapters (mocked HTTP) and the
human-in-the-loop collection-prompt scaffold."""

from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

from _plugin_loader import load_plugin

load_plugin()

from business_to_spec.adapters import is_safe_fetch_url  # noqa: E402
from business_to_spec.adapters.apify import ApifyAdapter  # noqa: E402
from business_to_spec.adapters.firecrawl import FirecrawlAdapter  # noqa: E402
from business_to_spec.adapters.interactive import (  # noqa: E402
    human_prompt_for_category,
    human_prompt_for_source_type,
)
from business_to_spec.adapters.places import GooglePlacesAdapter  # noqa: E402
from business_to_spec.adapters.serpapi import SerpApiAdapter  # noqa: E402
from business_to_spec.adapters.yelp import YelpFusionAdapter  # noqa: E402


class _FakeResponse:
    """Minimal stand-in for the object returned by urllib.request.urlopen."""

    def __init__(self, payload):
        self._data = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestApifyAdapter(unittest.TestCase):
    def setUp(self):
        os.environ["APIFY_TOKEN"] = "test-token"

    def tearDown(self):
        os.environ.pop("APIFY_TOKEN", None)

    def test_default_actor_uses_tilde_not_slash(self):
        adapter = ApifyAdapter()
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            return _FakeResponse([{"text": "hello"}])

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.fetch("https://example.com")
        self.assertTrue(result["success"])
        self.assertIn("apify~website-content-crawler", captured["url"])
        self.assertNotIn("apify/website-content-crawler", captured["url"])

    def test_slash_actor_is_normalized_to_tilde(self):
        adapter = ApifyAdapter()
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            return _FakeResponse([{"text": "hello"}])

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            adapter.fetch("https://example.com", actor="someone/some-actor")
        self.assertIn("someone~some-actor", captured["url"])

    def test_apify_error_object_on_200_is_surfaced(self):
        adapter = ApifyAdapter()

        def fake_urlopen(req, timeout=None):
            return _FakeResponse({"error": {"message": "boom"}})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.fetch("https://example.com")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "boom")

    def test_empty_dataset_is_failure(self):
        adapter = ApifyAdapter()

        def fake_urlopen(req, timeout=None):
            return _FakeResponse([])

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.fetch("https://example.com")
        self.assertFalse(result["success"])


class TestFirecrawlAdapter(unittest.TestCase):
    def setUp(self):
        os.environ["FIRECRAWL_API_KEY"] = "test-key"

    def tearDown(self):
        os.environ.pop("FIRECRAWL_API_KEY", None)

    def test_requests_markdown_format(self):
        adapter = FirecrawlAdapter()
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _FakeResponse({"success": True, "data": {"markdown": "# Title"}})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.fetch("https://example.com")
        self.assertTrue(result["success"])
        self.assertEqual(captured["body"]["formats"], ["markdown"])

    def test_top_level_failure_is_surfaced(self):
        adapter = FirecrawlAdapter()

        def fake_urlopen(req, timeout=None):
            return _FakeResponse({"success": False, "error": "rate limited"})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.fetch("https://example.com")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "rate limited")

    def test_empty_content_is_failure(self):
        adapter = FirecrawlAdapter()

        def fake_urlopen(req, timeout=None):
            return _FakeResponse({"success": True, "data": {}})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.fetch("https://example.com")
        self.assertFalse(result["success"])


class TestGooglePlacesAdapter(unittest.TestCase):
    def setUp(self):
        os.environ["GOOGLE_PLACES_API_KEY"] = "test-key"

    def tearDown(self):
        os.environ.pop("GOOGLE_PLACES_API_KEY", None)

    def test_request_denied_status_is_surfaced_as_error(self):
        adapter = GooglePlacesAdapter()

        def fake_urlopen(url, timeout=None):
            return _FakeResponse({"status": "REQUEST_DENIED", "results": []})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.search("Example Cafe")
        self.assertEqual(len(result), 1)
        self.assertIn("error", result[0])
        self.assertEqual(result[0]["status"], "REQUEST_DENIED")

    def test_ok_status_returns_results(self):
        adapter = GooglePlacesAdapter()

        def fake_urlopen(url, timeout=None):
            return _FakeResponse({"status": "OK", "results": [{"name": "Example Cafe"}]})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.search("Example Cafe")
        self.assertEqual(result[0]["name"], "Example Cafe")


class TestYelpAdapter(unittest.TestCase):
    def setUp(self):
        os.environ["YELP_API_KEY"] = "test-key"

    def tearDown(self):
        os.environ.pop("YELP_API_KEY", None)

    def test_missing_location_fails_fast_without_calling_api(self):
        adapter = YelpFusionAdapter()
        with patch("urllib.request.urlopen") as mock_urlopen:
            result = adapter.search("Example Cafe")
        mock_urlopen.assert_not_called()
        self.assertIn("error", result[0])

    def test_with_location_calls_api_and_parses_results(self):
        adapter = YelpFusionAdapter()

        def fake_urlopen(req, timeout=None):
            return _FakeResponse({"businesses": [{"name": "Example Cafe"}]})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.search("Example Cafe", location="Canggu, Bali")
        self.assertEqual(result[0]["name"], "Example Cafe")


class TestSerpApiAdapter(unittest.TestCase):
    def setUp(self):
        os.environ["SERPAPI_KEY"] = "test-key"

    def tearDown(self):
        os.environ.pop("SERPAPI_KEY", None)

    def test_error_field_is_surfaced(self):
        adapter = SerpApiAdapter()

        def fake_urlopen(url, timeout=None):
            return _FakeResponse({"error": "Invalid API key"})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = adapter.search("Example Cafe")
        self.assertEqual(result, [{"error": "Invalid API key"}])


class TestSSRFGuard(unittest.TestCase):
    def test_blocks_non_http_scheme(self):
        safe, _ = is_safe_fetch_url("file:///etc/passwd")
        self.assertFalse(safe)

    def test_blocks_loopback(self):
        safe, _ = is_safe_fetch_url("http://127.0.0.1/admin")
        self.assertFalse(safe)

    def test_blocks_link_local_metadata_endpoint(self):
        safe, _ = is_safe_fetch_url("http://169.254.169.254/latest/meta-data/")
        self.assertFalse(safe)

    def test_allows_public_https(self):
        safe, _ = is_safe_fetch_url("https://example.com/menu")
        self.assertTrue(safe)


class TestHumanPrompts(unittest.TestCase):
    def test_known_source_type_has_specific_prompt(self):
        prompt = human_prompt_for_source_type("MENU")
        self.assertIn("menu", prompt.lower())

    def test_category_alias_resolves_to_same_prompt(self):
        prompt = human_prompt_for_category("reviews")
        self.assertEqual(prompt, human_prompt_for_source_type("REVIEW"))

    def test_unknown_category_defaults_gracefully(self):
        prompt = human_prompt_for_category("totally-unknown-category")
        self.assertTrue(prompt)


if __name__ == "__main__":
    unittest.main()
