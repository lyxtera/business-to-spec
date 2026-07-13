"""Optional Google Places adapter.

Uses the legacy Places API (Text Search) for broad backward compatibility.
Google is migrating to "Places API (New)"
(POST https://places.googleapis.com/v1/places:searchText with an
X-Goog-Api-Key header and a required X-Goog-FieldMask); some newly created
GCP projects may not have the legacy API enabled. If search() reports a
REQUEST_DENIED status, the caller should treat Google Places as unavailable
for that project and fall back to the human-in-the-loop prompt or SerpAPI.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.error
import urllib.request
from typing import Any

from .base import SourceAdapter


class GooglePlacesAdapter(SourceAdapter):
    name = "google_places"
    requires_env = ["GOOGLE_PLACES_API_KEY"]

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        if not self.is_available():
            return [{"error": self.unavailable_message()}]
        params = urllib.parse.urlencode(
            {"query": query, "key": os.environ["GOOGLE_PLACES_API_KEY"]}
        )
        url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?{params}"
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            status = data.get("status", "OK")
            if status != "OK" and status != "ZERO_RESULTS":
                # REQUEST_DENIED / OVER_QUERY_LIMIT / INVALID_REQUEST all used
                # to silently return an empty list; surface them as errors so
                # callers don't mistake "no key/quota" for "no results".
                return [
                    {
                        "error": data.get("error_message") or f"Google Places API status: {status}",
                        "status": status,
                    }
                ]
            return [
                {
                    "name": p.get("name"),
                    "place_id": p.get("place_id"),
                    "address": p.get("formatted_address"),
                    "rating": p.get("rating"),
                    "types": p.get("types", []),
                }
                for p in data.get("results", [])[:5]
            ]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            return [{"error": str(exc)}]

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        return {"success": False, "url": url, "error": "Use place_id search; direct URL fetch not implemented."}
