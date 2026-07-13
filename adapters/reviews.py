"""Review source normalization helpers."""

from __future__ import annotations

from typing import Any


def normalize_reviews(raw_reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for review in raw_reviews:
        normalized.append(
            {
                "source": review.get("source", "unknown"),
                "rating": review.get("rating", 0),
                "date": review.get("date", ""),
                "text": review.get("text", ""),
                "url": review.get("url", ""),
            }
        )
    return normalized
