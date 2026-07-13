"""Review theme and complaint mining."""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from ..models import Confidence
from ..storage import analysis_dir, normalized_dir, write_json

THEME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "coffee_quality": ("coffee", "espresso", "latte", "barista", "brew"),
    "food_quality": ("food", "breakfast", "brunch", "toast", "eggs", "delicious", "tasty"),
    "service_speed": ("slow", "fast", "wait", "queue", "quick", "rushed"),
    "staff_friendliness": ("staff", "friendly", "rude", "service", "helpful", "attitude"),
    "ambience": ("ambience", "atmosphere", "decor", "cozy", "vibe", "music", "design"),
    "value_for_money": ("price", "expensive", "cheap", "worth", "overpriced", "affordable"),
    "cleanliness": ("clean", "dirty", "hygiene", "bathroom"),
    "seating_capacity": ("seating", "crowded", "full", "table", "space", "wifi"),
    "delivery_experience": ("delivery", "grab", "gojek", "takeaway", "take away"),
}

OCCASION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "weekday breakfast": ("morning", "breakfast", "commute", "before work"),
    "weekend brunch": ("brunch", "weekend", "sunday", "saturday"),
    "remote work coffee": ("laptop", "work", "wifi", "remote", "study"),
    "tourist brunch": ("tourist", "vacation", "holiday", "travel"),
    "grab-and-go": ("takeaway", "grab and go", "quick coffee", "on the go"),
}

COMPLAINT_MARKERS = ("bad", "worst", "never again", "disappoint", "cold", "rude", "dirty", "overpriced", "slow")
PRAISE_MARKERS = ("love", "best", "amazing", "excellent", "favorite", "perfect", "great")


def _match_themes(text: str) -> list[str]:
    text_l = text.lower()
    return [theme for theme, keywords in THEME_KEYWORDS.items() if any(k in text_l for k in keywords)]


def _match_occasions(text: str) -> list[str]:
    text_l = text.lower()
    return [occ for occ, keywords in OCCASION_KEYWORDS.items() if any(k in text_l for k in keywords)]


def _extract_product_mentions(text: str, menu_names: list[str] | None = None) -> list[str]:
    mentions: list[str] = []
    text_l = text.lower()
    for name in menu_names or []:
        if name.lower() in text_l:
            mentions.append(name)
    for kw in ("avocado toast", "flat white", "pancakes", "eggs benedict", "croissant"):
        if kw in text_l and kw not in mentions:
            mentions.append(kw.title())
    return mentions


def mine_reviews(
    reviews: list[dict[str, Any]],
    *,
    business_type: str = "cafe",
    menu_names: list[str] | None = None,
) -> dict[str, Any]:
    theme_counts: Counter[str] = Counter()
    occasion_counts: Counter[str] = Counter()
    product_counts: Counter[str] = Counter()
    complaint_vectors: Counter[str] = Counter()
    repeat_drivers: Counter[str] = Counter()
    bottlenecks: Counter[str] = Counter()

    for review in reviews:
        text = (review.get("text") or "").strip()
        if not text:
            continue
        text_l = text.lower()
        themes = _match_themes(text)
        for theme in themes:
            theme_counts[theme] += 1

        for occ in _match_occasions(text):
            occasion_counts[occ] += 1

        for product in _extract_product_mentions(text, menu_names):
            product_counts[product] += 1

        if any(m in text_l for m in COMPLAINT_MARKERS):
            for theme in themes:
                complaint_vectors[theme] += 1
            if "wait" in text_l or "queue" in text_l or "slow" in text_l:
                bottlenecks["queue_or_wait_time"] += 1
            if "crowded" in text_l or "full" in text_l:
                bottlenecks["seating_capacity"] += 1

        if any(m in text_l for m in PRAISE_MARKERS):
            for theme in themes:
                repeat_drivers[theme] += 1

    def _top(counter: Counter[str], n: int = 5) -> list[dict[str, Any]]:
        total = sum(counter.values()) or 1
        return [
            {
                "theme": key,
                "count": count,
                "confidence": Confidence.STRONGLY_INFERRED.value if count >= 2 else Confidence.WEAKLY_INFERRED.value,
                "share": round(count / total, 2),
            }
            for key, count in counter.most_common(n)
        ]

    return {
        "business_type": business_type,
        "review_count": len(reviews),
        "themes": _top(theme_counts),
        "customer_occasions": _top(occasion_counts),
        "product_mentions": _top(product_counts),
        "complaint_vectors": _top(complaint_vectors),
        "repeat_drivers": _top(repeat_drivers),
        "bottlenecks": _top(bottlenecks),
    }


def save_review_analysis(project_id: str, result: dict[str, Any]) -> None:
    write_json(normalized_dir(project_id) / "reviews.json", result)
    md_lines = ["# Review Analysis", ""]
    md_lines.append(f"Reviews analyzed: {result.get('review_count', 0)}")
    md_lines.append("")
    for section in ("themes", "customer_occasions", "complaint_vectors", "bottlenecks"):
        md_lines.append(f"## {section.replace('_', ' ').title()}")
        for row in result.get(section, []):
            md_lines.append(f"- {row['theme']} ({row['count']}, {row['confidence']})")
        md_lines.append("")
    (analysis_dir(project_id) / "review_themes.md").parent.mkdir(parents=True, exist_ok=True)
    (analysis_dir(project_id) / "review_themes.md").write_text("\n".join(md_lines), encoding="utf-8")
