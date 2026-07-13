"""Maps/local listing adapter helpers."""

from __future__ import annotations

from typing import Any

from .places import GooglePlacesAdapter
from .serpapi import SerpApiAdapter
from .yelp import YelpFusionAdapter


def search_local_business(query: str, location: str = "") -> list[dict[str, Any]]:
    """Try structured local-search adapters in order; each returns a list of
    dicts with an "error" key on failure rather than raising, so trying the
    next adapter is always safe."""
    full_query = f"{query} {location}".strip()
    for adapter in (GooglePlacesAdapter(), YelpFusionAdapter(), SerpApiAdapter()):
        if not adapter.is_available():
            continue
        results = adapter.search(full_query, location=location)
        if results and not all("error" in r for r in results):
            return results
    return [
        {
            "note": (
                "No structured local-search adapter is configured or all returned "
                "errors. Configure GOOGLE_PLACES_API_KEY, YELP_API_KEY, or SERPAPI_KEY, "
                "or ask the user directly for the business's Maps/Yelp listing details."
            )
        }
    ]
