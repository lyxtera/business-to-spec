"""Shared sector detection and taxonomy data loading.

Centralizes business_type -> sector resolution so every analyzer agrees on
the same sector for the same project, and fixes the substring-matching bug
where a generic word like "service" appearing inside an unrelated
business_type string (e.g. "self-service cafe", "full-service restaurant")
used to incorrectly win over the real sector.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

from ..config import get_plugin_root

# Fixed priority order: more specific sectors are checked before the
# catch-all local_service bucket, so a word like "service" inside an
# otherwise cafe/restaurant/retail business_type never mis-routes it.
SECTORS: tuple[str, ...] = ("cafe", "restaurant", "retail", "local_service")

DEFAULT_ALIASES: dict[str, list[str]] = {
    "cafe": ["breakfast-cafe", "coffee-shop", "cafe", "coffee shop"],
    "restaurant": ["restaurant", "qsr", "fast-casual", "bakery", "bar"],
    "retail": ["retail", "storefront", "boutique", "shop", "store"],
    "local_service": [
        "local-service",
        "service-business",
        "wellness",
        "fitness",
        "service",
        "services",
    ],
}


@lru_cache(maxsize=None)
def _load_data(name: str) -> dict[str, Any]:
    path = get_plugin_root() / "data" / name
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def sector_taxonomy() -> dict[str, Any]:
    return _load_data("sector_taxonomy.json")


def equipment_taxonomy() -> dict[str, Any]:
    return _load_data("equipment_taxonomy.json")


def default_cost_ranges() -> dict[str, Any]:
    return _load_data("default_cost_ranges.json")


def service_model_taxonomy() -> dict[str, Any]:
    return _load_data("service_model_taxonomy.json")


def permit_checklist_seed() -> dict[str, Any]:
    return _load_data("permit_checklist_seed.json")


def _word_match(term: str, text: str) -> bool:
    """Match `term` in `text` on word/hyphen boundaries (not as a bare
    substring), so "service" doesn't match inside "servicey" and so
    hyphenated aliases like "breakfast-cafe" match the plain word "cafe"
    surrounded by hyphens or spaces."""
    if not term:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None


def detect_sector(business_type: str) -> str:
    """Resolve free-text business_type into one of SECTORS.

    Uses data/sector_taxonomy.json aliases (falling back to DEFAULT_ALIASES
    for any sector missing from the data file), checked in SECTORS priority
    order so the first, most-specific match wins.
    """
    text = (business_type or "").strip().lower()
    if not text:
        return "cafe"
    taxonomy = sector_taxonomy()
    for sector in SECTORS:
        aliases = taxonomy.get(sector, {}).get("aliases") or DEFAULT_ALIASES.get(sector, [sector])
        for alias in aliases:
            if _word_match(alias.lower(), text):
                return sector
    return "cafe"


def sector_daypart_hints(sector: str) -> list[str]:
    return sector_taxonomy().get(sector, {}).get("dayparts", [])


def sector_equipment(sector: str) -> dict[str, Any]:
    taxonomy = equipment_taxonomy()
    return taxonomy.get(sector, taxonomy.get("cafe", {}))


def sector_cost_defaults(sector: str) -> dict[str, Any]:
    ranges = default_cost_ranges()
    return ranges.get(sector, ranges.get("cafe", {}))


def sector_service_models(sector: str) -> list[str]:
    return service_model_taxonomy().get(sector, [])


def sector_permit_checklist(sector: str) -> list[str]:
    return permit_checklist_seed().get(sector, permit_checklist_seed().get("cafe", []))
