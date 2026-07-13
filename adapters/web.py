"""Manual and generic web adapters."""

from __future__ import annotations

from typing import Any

from .base import SourceAdapter


class HermesManualAdapter(SourceAdapter):
    name = "manual"
    requires_env: list[str] = []

    def is_available(self) -> bool:
        return True

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        return [{"query": query, "note": "Use Hermes web/search tools and pass content to b2s_add_evidence."}]

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        content = kwargs.get("html_or_text") or kwargs.get("content") or ""
        return {
            "url": url,
            "content": content,
            "source": "manual",
            "success": bool(content),
        }


class WebAdapter(SourceAdapter):
    name = "web"
    requires_env: list[str] = []

    def is_available(self) -> bool:
        return True

    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        return HermesManualAdapter().search(query, **kwargs)

    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        return HermesManualAdapter().fetch(url, **kwargs)
