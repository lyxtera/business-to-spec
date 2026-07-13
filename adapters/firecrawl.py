"""Optional Firecrawl adapter."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from .base import SourceAdapter


class FirecrawlAdapter(SourceAdapter):
    name = "firecrawl"
    requires_env = ["FIRECRAWL_API_KEY"]

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        if not self.is_available():
            return {"success": False, "error": self.unavailable_message()}
        api_key = os.environ["FIRECRAWL_API_KEY"]
        # Explicitly request markdown (Firecrawl's default output formats can
        # vary); without this the response may omit `data.markdown`.
        payload = json.dumps({"url": url, "formats": ["markdown"]}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.firecrawl.dev/v1/scrape",
            data=payload,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            # Firecrawl can return HTTP 200 with a top-level {"success": false,
            # "error": "..."} body; treat that as a failure instead of success.
            if data.get("success") is False:
                return {
                    "success": False,
                    "url": url,
                    "error": data.get("error") or "Firecrawl returned success=false",
                    "source": self.name,
                }
            content = (data.get("data") or {}).get("markdown") or (data.get("data") or {}).get("content") or ""
            if not content:
                return {
                    "success": False,
                    "url": url,
                    "error": "Firecrawl returned no markdown/content for this URL",
                    "source": self.name,
                }
            return {"success": True, "url": url, "content": content, "source": self.name}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            return {"success": False, "url": url, "error": str(exc), "source": self.name}

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        return [{"query": query, "error": "Firecrawl search not implemented; fetch URLs directly."}]
