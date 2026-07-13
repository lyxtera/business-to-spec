"""Adapter registry and selection.

Design: adapters are optional, secondary automation. The primary, default
path is human-in-the-loop (see interactive.py) - the agent asks a human for
the needed evidence and stores it via b2s_add_evidence. fetch_with_adapters
tries paid adapters only if configured, and always returns a concrete
`human_prompt` on failure so the agent has an explicit next question.
"""

from __future__ import annotations

import ipaddress
import urllib.parse
from typing import Any

from .apify import ApifyAdapter
from .firecrawl import FirecrawlAdapter
from .interactive import human_prompt_for_category
from .places import GooglePlacesAdapter
from .serpapi import SerpApiAdapter
from .web import HermesManualAdapter, WebAdapter
from .yelp import YelpFusionAdapter

ALL_ADAPTERS = [
    HermesManualAdapter(),
    WebAdapter(),
    FirecrawlAdapter(),
    ApifyAdapter(),
    SerpApiAdapter(),
    GooglePlacesAdapter(),
    YelpFusionAdapter(),
]

_ALLOWED_SCHEMES = {"http", "https"}
_BLOCKED_HOSTS = {"localhost", "0.0.0.0", "metadata.google.internal"}


def available_adapters() -> list[str]:
    return [a.name for a in ALL_ADAPTERS if a.is_available()]


def get_adapter(name: str):
    for adapter in ALL_ADAPTERS:
        if adapter.name == name:
            return adapter
    return None


def is_safe_fetch_url(url: str) -> tuple[bool, str]:
    """Minimal SSRF guard for user-supplied URLs handed to third-party
    fetch adapters (Firecrawl/Apify). Rejects non-http(s) schemes and
    obvious loopback/link-local/private targets. This is a best-effort
    client-side check, not a substitute for the adapters' own protections.
    """
    try:
        parsed = urllib.parse.urlparse((url or "").strip())
    except ValueError:
        return False, "URL could not be parsed"
    if parsed.scheme.lower() not in _ALLOWED_SCHEMES:
        return False, f"URL scheme '{parsed.scheme}' is not allowed (only http/https)"
    host = (parsed.hostname or "").lower()
    if not host:
        return False, "URL has no host"
    if host in _BLOCKED_HOSTS:
        return False, f"URL host '{host}' is blocked"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None and (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved):
        return False, f"URL resolves to a non-public IP address ({host})"
    return True, ""


def fetch_with_adapters(
    url: str,
    *,
    html_or_text: str = "",
    preferred: str = "",
    source_hint: str = "website",
) -> dict[str, Any]:
    if html_or_text:
        return HermesManualAdapter().fetch(url, html_or_text=html_or_text)

    if url:
        safe, reason = is_safe_fetch_url(url)
        if not safe:
            return {
                "success": False,
                "error": f"Refused to fetch URL: {reason}",
                "human_prompt": human_prompt_for_category(source_hint),
            }

    if preferred:
        adapter = get_adapter(preferred)
        if adapter and adapter.is_available():
            result = adapter.fetch(url)
            if not result.get("success"):
                result["human_prompt"] = human_prompt_for_category(source_hint)
            return result
        if adapter:
            return {
                "success": False,
                "error": adapter.unavailable_message(),
                "human_prompt": human_prompt_for_category(source_hint),
            }

    for adapter in (FirecrawlAdapter(), ApifyAdapter()):
        if adapter.is_available():
            result = adapter.fetch(url)
            if result.get("success"):
                return result

    return {
        "success": False,
        "error": "No fetch adapter available. Pass html_or_text or configure FIRECRAWL_API_KEY/APIFY_TOKEN.",
        "available_adapters": available_adapters(),
        "human_prompt": human_prompt_for_category(source_hint),
    }
