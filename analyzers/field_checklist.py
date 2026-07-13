"""Sector-aware field research checklist.

Shared by spec_writer.py (spec section 18) and tools.export_project
(field_research_checklist.md) so the two never drift out of sync.
"""

from __future__ import annotations

from ..config import get_plugin_root
from ..storage import read_text
from .sector import sector_permit_checklist

SECTOR_FIELD_CHECKLIST: dict[str, list[str]] = {
    "cafe": [
        "Mystery-shop peak weekday-breakfast and weekend-brunch service",
        "Capture menu prices and portion sizes on-site",
        "Observe queue, seating turns, and BOH throughput",
        "Visit 3 direct competitors in trade area",
        "Collect supplier and equipment quotes",
    ],
    "restaurant": [
        "Mystery-shop peak lunch and dinner service",
        "Capture menu prices, portion sizes, and prime-cost inputs on-site",
        "Observe table turn times and kitchen ticket times",
        "Visit 3 direct competitors in trade area",
        "Check delivery-platform listings and commission rates",
    ],
    "retail": [
        "Visit the store during peak and off-peak footfall windows",
        "Capture product prices, SKU count, and shelf/merchandising layout",
        "Observe checkout queue length and conversion (browsers vs. buyers)",
        "Visit 3 direct competitors in trade area",
        "Check supplier/wholesale pricing and minimum order quantities",
    ],
    "local_service": [
        "Request a live quote/booking as a mystery customer",
        "Capture pricing tiers, service-area radius, and lead-time-to-booking",
        "Observe technician dispatch/travel patterns if visiting in person",
        "Identify 3 direct competitors serving the same service area",
        "Check insurance, licensing, and vehicle/equipment permit requirements",
    ],
}


def build_field_checklist(sector: str) -> list[str]:
    """Return the full field-validation checklist for a sector: the
    sector-specific observation tasks plus a permit line per
    data/permit_checklist_seed.json entry for that sector."""
    items = list(SECTOR_FIELD_CHECKLIST.get(sector, SECTOR_FIELD_CHECKLIST["cafe"]))
    items += [f"Verify permit: {p} (with local authority)" for p in sector_permit_checklist(sector)]
    return items


def field_checklist_categories() -> list[str]:
    """Read the checklist category legend verbatim from
    templates/field_research_checklist_template.md, so that template file
    drives the exported checklist's structure instead of sitting unused."""
    path = get_plugin_root() / "templates" / "field_research_checklist_template.md"
    return [ln.strip()[2:] for ln in read_text(path).splitlines() if ln.strip().startswith("- ")]
