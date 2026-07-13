"""Business profile normalization from evidence."""

from __future__ import annotations

import re
from typing import Any

from ..evidence import read_evidence
from ..models import Confidence
from ..storage import normalized_dir, write_json
from .sector import detect_sector, sector_daypart_hints

DAY_NAMES = (
    "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    "|mon|tue|wed|thu|fri|sat|sun|daily|everyday|weekdays?|weekends?"
)
# e.g. "Mon-Fri 7:00-17:00", "Daily 7am - 9pm", "Sat/Sun 8:00 - 15:00"
_HOURS_PATTERN = re.compile(
    rf"((?:{DAY_NAMES})(?:\s*[-/,&]\s*(?:{DAY_NAMES}))*)\s*[:\-]?\s*"
    r"(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\s*(?:-|to|–|—)\s*"
    r"(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)",
    re.I,
)


# Restaurant-type detection (plan.md sec. 2.2/7.3): keyword signals checked
# in priority order, most-specific/least-ambiguous first, so e.g. "fine
# dining bar" resolves to fine_dining rather than bar.
RESTAURANT_TYPE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "fine_dining": ("fine dining", "tasting menu", "chef's table", "michelin", "degustation"),
    "bakery": ("bakery", "patisserie", "boulangerie"),
    "bar": ("bar", "pub", "gastropub", "taproom", "brewery", "cocktail"),
    "qsr": ("fast food", "drive-thru", "drive-through", "counter service", "qsr"),
    "fast_casual": ("fast casual", "build your own", "order at counter"),
    "delivery_heavy": ("delivery only", "cloud kitchen", "ghost kitchen", "dark kitchen"),
    "casual": ("casual dining", "family restaurant", "bistro", "diner"),
}
DEFAULT_RESTAURANT_TYPE = "casual"


def detect_restaurant_type(evidence_items) -> tuple[str, str]:
    """Detect restaurant sub-type from evidence text.

    Returns (type, confidence). Falls back to DEFAULT_RESTAURANT_TYPE with
    confidence="unknown" when no keyword signal is found - this must never
    be presented as an observed fact.
    """
    combined = " ".join((item.raw_text or "").lower() for item in evidence_items)
    for r_type, keywords in RESTAURANT_TYPE_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            return r_type, Confidence.STRONGLY_INFERRED.value
    return DEFAULT_RESTAURANT_TYPE, Confidence.UNKNOWN.value


def _extract_opening_hours(items) -> tuple[dict[str, str], bool]:
    """Best-effort opening-hours extraction from raw evidence text.

    Returns (hours_by_day_group, was_detected). This is a heuristic text
    scrape, not a verified schedule, so callers must label it accordingly
    (weakly_inferred) rather than presenting it as observed fact.
    """
    hours: dict[str, str] = {}
    for item in items:
        text = item.raw_text or ""
        for match in _HOURS_PATTERN.finditer(text):
            days, start, end = match.group(1), match.group(2), match.group(3)
            key = re.sub(r"\s+", " ", days.strip().title())
            hours[key] = f"{start.strip()} - {end.strip()}"
    return hours, bool(hours)


def build_business_profile(project_id: str, project: dict[str, Any]) -> dict[str, Any]:
    items = read_evidence(project_id)
    service_modes: set[str] = set()
    occasions: set[str] = set()
    known_unknowns: list[str] = []

    for item in items:
        text = (item.raw_text or "").lower()
        if "dine" in text or "dine-in" in text:
            service_modes.add("dine_in")
        if "takeaway" in text or "take away" in text or "to go" in text:
            service_modes.add("takeaway")
        if "delivery" in text:
            service_modes.add("delivery")
        if "reservation" in text or "book" in text:
            service_modes.add("reservation")
        if "breakfast" in text:
            occasions.add("weekday breakfast")
        if "brunch" in text:
            occasions.add("weekend brunch")
        if "wifi" in text or "laptop" in text:
            occasions.add("remote work coffee")

    if not service_modes:
        service_modes.update({"dine_in", "takeaway"})
        known_unknowns.append("Service modes not directly observed")

    sector = detect_sector(project.get("business_type", ""))
    hours, hours_detected = _extract_opening_hours(items)
    if not hours_detected:
        known_unknowns.append("Opening hours not directly observed; field-validate on site")
    default_occasions = sector_daypart_hints(sector) or ["weekday breakfast", "weekend brunch"]

    restaurant_type, restaurant_type_confidence = (None, None)
    if sector == "restaurant":
        restaurant_type, restaurant_type_confidence = detect_restaurant_type(items)
        if restaurant_type_confidence == Confidence.UNKNOWN.value:
            known_unknowns.append(
                "Restaurant sub-type (QSR/fast-casual/casual/fine-dining/bakery/bar) "
                "not directly observed; defaulted to 'casual'"
            )

    profile = {
        "name": project.get("reference_business", ""),
        "business_type": project.get("business_type", ""),
        "sector": sector,
        "restaurant_type": restaurant_type,
        "restaurant_type_confidence": restaurant_type_confidence,
        "locations": [project.get("reference_location", "")] if project.get("reference_location") else [],
        "target_location": project.get("target_location", ""),
        "opening_hours": hours,
        "opening_hours_confidence": (
            Confidence.WEAKLY_INFERRED.value if hours_detected else Confidence.UNKNOWN.value
        ),
        "service_modes": sorted(service_modes),
        "customer_occasions": sorted(occasions) or default_occasions,
        "price_positioning": "mid-premium",
        "visual_positioning": [],
        "social_proof": {},
        "known_unknowns": known_unknowns,
        "confidence": Confidence.STRONGLY_INFERRED.value if items else Confidence.WEAKLY_INFERRED.value,
    }
    write_json(normalized_dir(project_id) / "business_profile.json", profile)
    return profile
