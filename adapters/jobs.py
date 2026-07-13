"""Job posting signal helpers."""

from __future__ import annotations

from typing import Any


def extract_roles_from_jobs(jobs: list[dict[str, Any]]) -> list[str]:
    roles: set[str] = set()
    for job in jobs:
        title = (job.get("title") or job.get("role") or "").lower()
        for role in ("barista", "line cook", "manager", "server", "cashier", "prep"):
            if role in title:
                roles.add(role)
    return sorted(roles)
