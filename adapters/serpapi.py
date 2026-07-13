"""Optional SerpAPI adapter."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.error
import urllib.request
from typing import Any

from .base import SourceAdapter


class SerpApiAdapter(SourceAdapter):
    name = "serpapi"
    requires_env = ["SERPAPI_KEY"]

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        if not self.is_available():
            return [{"error": self.unavailable_message()}]
        params = urllib.parse.urlencode(
            {"engine": "google", "q": query, "api_key": os.environ["SERPAPI_KEY"]}
        )
        url = f"https://serpapi.com/search.json?{params}"
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            # SerpAPI can return HTTP 200 with {"error": "..."} (e.g. invalid
            # key, out of searches); surface it instead of an empty list.
            if data.get("error"):
                return [{"error": data["error"]}]
            results = []
            for item in data.get("organic_results", [])[:5]:
                results.append({"title": item.get("title"), "url": item.get("link"), "snippet": item.get("snippet")})
            return results
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            return [{"error": str(exc)}]

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        return {"success": False, "url": url, "error": "Use search then Hermes fetch; SerpAPI fetch not implemented."}
