"""Optional Yelp Fusion adapter."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.error
import urllib.request
from typing import Any

from .base import SourceAdapter


class YelpFusionAdapter(SourceAdapter):
    name = "yelp"
    requires_env = ["YELP_API_KEY"]

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        if not self.is_available():
            return [{"error": self.unavailable_message()}]
        # Yelp Fusion requires either `location` or `latitude`+`longitude`;
        # sending neither returns HTTP 400. Fail fast with a clear message
        # instead of firing an incomplete request.
        location = kwargs.get("location", "")
        latitude = kwargs.get("latitude")
        longitude = kwargs.get("longitude")
        if not location and not (latitude and longitude):
            return [
                {
                    "error": (
                        "Yelp Fusion search requires a 'location' (city/area string) or "
                        "'latitude'+'longitude'; none was provided."
                    )
                }
            ]
        params_dict: dict[str, Any] = {"term": query, "limit": 5}
        if location:
            params_dict["location"] = location
        else:
            params_dict["latitude"] = latitude
            params_dict["longitude"] = longitude
        params = urllib.parse.urlencode(params_dict)
        url = f"https://api.yelp.com/v3/businesses/search?{params}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['YELP_API_KEY']}"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if "error" in data:
                error = data["error"]
                message = error.get("description") if isinstance(error, dict) else str(error)
                return [{"error": message or "Yelp Fusion API error"}]
            return [
                {
                    "name": b.get("name"),
                    "url": b.get("url"),
                    "rating": b.get("rating"),
                    "review_count": b.get("review_count"),
                    "price": b.get("price"),
                }
                for b in data.get("businesses", [])
            ]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            return [{"error": str(exc)}]

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        return {"success": False, "url": url, "error": "Use Yelp search; pass business details to b2s_add_evidence."}
