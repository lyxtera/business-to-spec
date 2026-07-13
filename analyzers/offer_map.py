"""Strategic offer architecture from menu items and review signals."""

from __future__ import annotations

from typing import Any

from ..models import Confidence, MenuItem
from ..storage import analysis_dir, normalized_dir, read_json, write_json, write_text
from .menu_engineering import load_menu_items
from .sector import detect_sector, sector_service_models


def _items_by_role(items: list[MenuItem], role: str) -> list[str]:
    return [i.name for i in items if i.role == role]


def _load_review_data(project_id: str) -> dict[str, Any]:
    """Load the b2s_mine_reviews output saved by save_review_analysis, if any."""
    try:
        return read_json(normalized_dir(project_id) / "reviews.json", {}) or {}
    except Exception:
        return {}


def _load_business_profile(project_id: str) -> dict[str, Any]:
    try:
        return read_json(normalized_dir(project_id) / "business_profile.json", {}) or {}
    except Exception:
        return {}


def build_offer_map(
    project_id: str,
    *,
    menu_data: dict[str, Any] | None = None,
    review_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    menu_data = menu_data or load_menu_items(project_id)
    items: list[MenuItem] = menu_data.get("items", [])

    review_data = review_data if review_data is not None else _load_review_data(project_id)
    repeat_products = [p["theme"] for p in review_data.get("product_mentions", [])]
    review_bottlenecks = [b["theme"] for b in review_data.get("bottlenecks", [])]

    profile = _load_business_profile(project_id)
    sector = profile.get("sector") or detect_sector(profile.get("business_type", ""))
    observed_service_modes = set(profile.get("service_modes", []))
    sector_typical_modes = set(sector_service_models(sector))
    # service_model_taxonomy.json tags which service models are typical for
    # this sector; cross-reference with what was actually observed so a spec
    # doesn't silently assume e.g. delivery just because the sector supports it.
    service_models_tagging = {
        "observed": sorted(observed_service_modes),
        "typical_for_sector_but_not_observed": sorted(sector_typical_modes - observed_service_modes),
        "confidence": Confidence.OBSERVED.value if observed_service_modes else Confidence.UNKNOWN.value,
    }

    offer_map = {
        "core_offer": _items_by_role(items, "core") or [i.name for i in items[:3]],
        "differentiators": _items_by_role(items, "differentiator"),
        "table_stakes": ["card payment", "takeaway", "stable hours", "clean service"],
        "margin_engines": _items_by_role(items, "margin_engine") or [
            i.name for i in items if i.category in {"coffee", "pastry", "drink"}
        ],
        "traffic_drivers": _items_by_role(items, "traffic_driver") or menu_data.get("hero_items", []),
        "habit_loops": [
            "morning coffee routine",
            "weekend brunch social loop",
        ],
        "bottleneck_items": sorted(
            set(
                (_items_by_role(items, "operational_bottleneck") or [
                    i.name for i in items if i.category in {"breakfast_main", "toast"}
                ])
                + review_bottlenecks
            )
        ),
        "seasonal_or_limited_items": [i.name for i in items if "seasonal" in i.name.lower()],
        "upsell_paths": menu_data.get("addon_signals", []),
        "review_mentioned_products": repeat_products,
        "service_models": service_models_tagging,
        "confidence": Confidence.STRONGLY_INFERRED.value if (items or repeat_products) else Confidence.UNKNOWN.value,
    }

    write_json(analysis_dir(project_id) / "offer_map.json", offer_map)
    md = ["# Offer Architecture", ""]
    for key, value in offer_map.items():
        if key in ("confidence", "service_models"):
            continue
        md.append(f"## {key.replace('_', ' ').title()}")
        if isinstance(value, list):
            for item in value:
                md.append(f"- {item}")
        else:
            md.append(str(value))
        md.append("")
    md.append("## Service Models")
    md.append(f"- Observed: {', '.join(service_models_tagging['observed']) or 'none directly observed'}")
    md.append(
        f"- Typical for sector but not observed: "
        f"{', '.join(service_models_tagging['typical_for_sector_but_not_observed']) or 'none'}"
    )
    write_text(analysis_dir(project_id) / "offer_architecture.md", "\n".join(md))
    return offer_map
