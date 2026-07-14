"""Configuration constants for business-to-spec plugin."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_DATA_ROOT = Path.home() / ".business-to-spec" / "projects"

# Weighted required sources for cafe coverage scoring (plan.md Section 10.3).
CAFE_COVERAGE_WEIGHTS: dict[str, int] = {
    "official_website": 15,
    "menu_prices": 20,
    "maps_profile": 10,
    "reviews": 15,
    "competitors": 15,
    "photos": 10,
    "social": 5,
    "jobs": 5,
    "permits_or_local_rules": 5,
}

# Map evidence source_type values to coverage weight keys.
SOURCE_TYPE_TO_COVERAGE_KEY: dict[str, str] = {
    "WEBSITE": "official_website",
    "MENU": "menu_prices",
    "MAPS": "maps_profile",
    "REVIEW": "reviews",
    "COMPETITOR": "competitors",
    "PHOTO": "photos",
    "SOCIAL": "social",
    "JOB": "jobs",
    "PERMIT": "permits_or_local_rules",
}

COVERAGE_LABELS: list[tuple[int, int, str]] = [
    (0, 30, "weak, speculative"),
    (31, 55, "partial, many unknowns"),
    (56, 75, "usable directional spec"),
    (76, 90, "strong public reconstruction"),
    (91, 100, "strong public reconstruction plus validation inputs"),
]

VALID_CONFIDENCE_LABELS = frozenset(
    {"observed", "strongly_inferred", "weakly_inferred", "assumption", "unknown"}
)

VALID_SOURCE_TYPES = frozenset(
    {
        "WEBSITE",
        "MENU",
        "MAPS",
        "REVIEW",
        "SOCIAL",
        "PHOTO",
        "JOB",
        "PRESS",
        "PERMIT",
        "COMPETITOR",
        "USER",
        "INFERRED",
    }
)

VALID_DEPTHS = frozenset({"quick", "standard", "deep", "fdd_grade"})

# Human-readable descriptor for each depth mode, with the spec character it
# produces. Consumed by the CLI help text and the orchestrator loop steps.
DEPTH_DESCRIPTIONS: dict[str, str] = {
    "quick": "Fast, assumption-heavy spec from sector defaults; no evidence collection.",
    "standard": "Evidence-grounded spec requiring real website/menu/maps/reviews first.",
    "deep": "Standard plus assumption map, field-research checklist, and jobs/permits/supplier signals.",
    "fdd_grade": (
        "Franchise-disclosure-grade 29-section + 10-appendix operating spec with "
        "FDD-grade models and an evidence label on every claim."
    ),
}


def get_data_root() -> Path:
    """Resolve project data root from env or default."""
    override = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
    if override:
        return Path(override).expanduser()
    return DEFAULT_DATA_ROOT


def get_plugin_root() -> Path:
    """Return the plugin package root directory."""
    return Path(__file__).resolve().parent
