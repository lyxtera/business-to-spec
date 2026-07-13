"""Social signal placeholders."""

from __future__ import annotations

from typing import Any


def normalize_social_post(post: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": post.get("platform", "unknown"),
        "text": post.get("text", ""),
        "url": post.get("url", ""),
        "date": post.get("date", ""),
    }
