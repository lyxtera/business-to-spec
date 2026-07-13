"""Competitor matrix builder."""

from __future__ import annotations

from typing import Any

from ..models import Confidence
from ..storage import analysis_dir, normalized_dir, write_json, write_text


def build_competitor_matrix(
    project_id: str,
    *,
    competitors: list[dict[str, Any]],
    target_location: str = "",
    category: str = "",
) -> dict[str, Any]:
    direct: list[dict[str, Any]] = []
    indirect: list[dict[str, Any]] = []

    # Category keywords that signal a *direct* substitute (same occasion/format),
    # as opposed to merely having a price level, which indirect substitutes
    # (e.g. a bakery vs. a full breakfast cafe) can share too.
    category_l = (category or "").lower()
    direct_signal_terms = {
        term
        for term in (
            category_l,
            "cafe",
            "coffee",
            "breakfast",
            "brunch",
            "restaurant",
            "bistro",
            "diner",
        )
        if term
    }

    for comp in competitors:
        summary = (comp.get("menu_or_offer_summary") or comp.get("notes") or "").lower()
        entry = {
            "name": comp.get("name", ""),
            "location": comp.get("location", ""),
            "url": comp.get("url", ""),
            "rating": comp.get("rating", 0),
            "review_count": comp.get("review_count", 0),
            "price_level": comp.get("price_level", "unknown"),
            "summary": comp.get("menu_or_offer_summary") or comp.get("notes", ""),
            "confidence": Confidence.OBSERVED.value if comp.get("name") else Confidence.UNKNOWN.value,
        }
        # Direct = the offer summary/notes explicitly signal the same category
        # or occasion. Price level alone (e.g. "$$") does not distinguish
        # direct from indirect competitors, so it is no longer used here.
        if summary and any(term in summary for term in direct_signal_terms):
            direct.append(entry)
        else:
            indirect.append(entry)

    matrix = {
        "target_location": target_location,
        "category": category,
        "direct_competitors": direct,
        "indirect_competitors": indirect,
        "price_positioning_notes": "Compare average ticket and review density across direct competitors.",
        "differentiation_gaps": [
            "Faster weekday breakfast throughput",
            "Clear remote-work friendly seating",
            "Signature brunch item with strong margin",
        ],
        "saturation_notes": (
            f"Found {len(direct)} direct and {len(indirect)} indirect competitors "
            f"near {target_location or 'target area'}."
        ),
        "confidence": Confidence.OBSERVED.value if competitors else Confidence.UNKNOWN.value,
    }

    write_json(normalized_dir(project_id) / "competitors.json", matrix)
    md = ["# Competitor Matrix", ""]
    md.append(f"Target location: {target_location}")
    md.append("")
    md.append("## Direct Competitors")
    for row in direct:
        md.append(f"- **{row['name']}** ({row['location']}) — rating {row['rating']}, {row['price_level']}")
    md.append("")
    md.append("## Indirect Competitors")
    for row in indirect:
        md.append(f"- **{row['name']}** ({row['location']})")
    write_text(analysis_dir(project_id) / "competitor_matrix.md", "\n".join(md))
    return matrix
