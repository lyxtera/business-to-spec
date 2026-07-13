"""Optional Apify adapter."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from .base import SourceAdapter


class ApifyAdapter(SourceAdapter):
    name = "apify"
    requires_env = ["APIFY_TOKEN"]
    # Apify's REST API expects actorId in "username~actor-name" form (tilde),
    # not the "username/actor-name" form shown in the Apify Store UI.
    DEFAULT_ACTOR = "apify~website-content-crawler"

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        if not self.is_available():
            return {"success": False, "error": self.unavailable_message()}
        actor = kwargs.get("actor") or self.DEFAULT_ACTOR
        actor_id = actor.replace("/", "~")
        token = os.environ["APIFY_TOKEN"]
        run_url = f"https://api.apify.com/v2/acts/{actor_id}/run-sync-get-dataset-items?token={token}"
        payload = json.dumps({"startUrls": [{"url": url}]}).encode("utf-8")
        req = urllib.request.Request(run_url, data=payload, method="POST")
        req.add_header("Content-Type", "application/json")
        try:
            # Apify's own sync-run window is up to 300s; use a generous
            # client-side timeout so slow crawls aren't cut off first.
            with urllib.request.urlopen(req, timeout=280) as resp:
                items = json.loads(resp.read().decode("utf-8"))
            if isinstance(items, dict) and items.get("error"):
                error = items["error"]
                message = error.get("message") if isinstance(error, dict) else str(error)
                return {"success": False, "url": url, "error": message, "source": self.name}
            content = ""
            if isinstance(items, list) and items:
                content = items[0].get("text") or items[0].get("markdown") or json.dumps(items[0])
            if not content:
                return {
                    "success": False,
                    "url": url,
                    "error": "Apify actor returned an empty dataset for this URL",
                    "source": self.name,
                }
            return {"success": True, "url": url, "content": content, "source": self.name}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            return {"success": False, "url": url, "error": str(exc), "source": self.name}

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        return [{"query": query, "note": "Use Apify Google Maps actors externally; pass results to b2s_add_evidence."}]
