"""Refresh manifest, diffing, and material-change detection.

Snapshots capture not just evidence counts/coverage but the actual
observable state that a re-scrape can drift on: menu/catalog prices,
review complaint themes, the competitor set, and hiring signals. Each is
compared against MATERIAL_THRESHOLDS so refresh_project surfaces concrete,
actionable material changes instead of only a raw evidence-count delta.
"""

from __future__ import annotations

import json
from typing import Any

from .analyzers.menu_engineering import load_menu_items
from .evidence import read_evidence, summarize_evidence
from .models import utc_now_iso
from .storage import (
    change_log_path,
    normalized_dir,
    read_json,
    refresh_manifest_path,
    write_json,
)

MATERIAL_THRESHOLDS = {
    "menu_price_change_pct": 0.10,
    "review_complaint_spike": 3,
}

# Evidence source_types treated as hiring/job signals for the refresh diff.
_JOB_SOURCE_TYPES = {"JOB"}


def _menu_price_snapshot(project_id: str) -> dict[str, float]:
    menu = load_menu_items(project_id)
    prices: dict[str, float] = {}
    for item in menu.get("items", []):
        if item.price > 0:
            # Last-write-wins for duplicate names; menus rarely repeat a name.
            prices[item.name] = item.price
    return prices


def _review_complaint_snapshot(project_id: str) -> dict[str, int]:
    reviews = read_json(normalized_dir(project_id) / "reviews.json", {}) or {}
    return {row["theme"]: row["count"] for row in reviews.get("complaint_vectors", [])}


def _competitor_snapshot(project_id: str) -> list[str]:
    competitors = read_json(normalized_dir(project_id) / "competitors.json", {}) or {}
    names = [c.get("name", "") for c in competitors.get("direct_competitors", [])]
    names += [c.get("name", "") for c in competitors.get("indirect_competitors", [])]
    return sorted({n for n in names if n})


def _job_signal_snapshot(project_id: str) -> list[str]:
    roles: set[str] = set()
    for item in read_evidence(project_id):
        if item.source_type not in _JOB_SOURCE_TYPES:
            continue
        label = (item.title or item.raw_text.splitlines()[0] if item.raw_text else "").strip()
        if label:
            roles.add(label[:120])
    return sorted(roles)


def _snapshot(project_id: str) -> dict[str, Any]:
    items = read_evidence(project_id)
    return {
        "captured_at": utc_now_iso(),
        "evidence_count": len(items),
        "source_types": sorted({i.source_type for i in items}),
        "summary": summarize_evidence(project_id),
        "menu_prices": _menu_price_snapshot(project_id),
        "review_complaints": _review_complaint_snapshot(project_id),
        "competitors": _competitor_snapshot(project_id),
        "job_signals": _job_signal_snapshot(project_id),
    }


def save_refresh_manifest(project_id: str, snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    snap = snapshot or _snapshot(project_id)
    write_json(refresh_manifest_path(project_id), snap)
    return snap


def load_refresh_manifest(project_id: str) -> dict[str, Any]:
    return read_json(refresh_manifest_path(project_id), {})


def _diff_menu_prices(before: dict[str, float], after: dict[str, float]) -> list[dict[str, Any]]:
    threshold = MATERIAL_THRESHOLDS["menu_price_change_pct"]
    changes: list[dict[str, Any]] = []
    for name, old_price in before.items():
        new_price = after.get(name)
        if new_price is None or old_price <= 0:
            continue
        pct_change = (new_price - old_price) / old_price
        if abs(pct_change) >= threshold:
            changes.append(
                {
                    "item": name,
                    "before": old_price,
                    "after": new_price,
                    "pct_change": round(pct_change, 3),
                }
            )
    return changes


def _diff_review_complaints(before: dict[str, int], after: dict[str, int]) -> list[dict[str, Any]]:
    spike_threshold = MATERIAL_THRESHOLDS["review_complaint_spike"]
    spikes: list[dict[str, Any]] = []
    for theme, after_count in after.items():
        before_count = before.get(theme, 0)
        delta = after_count - before_count
        if delta >= spike_threshold:
            spikes.append({"theme": theme, "before": before_count, "after": after_count, "delta": delta})
    return spikes


def compare_snapshots(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    changes: list[dict[str, Any]] = []

    before_types = set(before.get("source_types", []))
    after_types = set(after.get("source_types", []))
    added_types = sorted(after_types - before_types)
    if added_types:
        changes.append({"type": "new_source_category", "detail": added_types, "material": True})

    if after.get("evidence_count", 0) > before.get("evidence_count", 0):
        delta = after["evidence_count"] - before["evidence_count"]
        changes.append({"type": "evidence_added", "detail": delta, "material": delta >= 1})

    before_cov = (before.get("summary") or {}).get("coverage", {}).get("score_pct", 0)
    after_cov = (after.get("summary") or {}).get("coverage", {}).get("score_pct", 0)
    if abs(after_cov - before_cov) >= 5:
        changes.append(
            {"type": "coverage_change", "detail": {"before": before_cov, "after": after_cov}, "material": True}
        )

    price_changes = _diff_menu_prices(before.get("menu_prices", {}), after.get("menu_prices", {}))
    if price_changes:
        changes.append(
            {
                "type": "menu_price_change",
                "detail": price_changes,
                "material": True,
                "threshold_pct": MATERIAL_THRESHOLDS["menu_price_change_pct"],
            }
        )

    complaint_spikes = _diff_review_complaints(
        before.get("review_complaints", {}), after.get("review_complaints", {})
    )
    if complaint_spikes:
        changes.append(
            {
                "type": "review_complaint_spike",
                "detail": complaint_spikes,
                "material": True,
                "threshold": MATERIAL_THRESHOLDS["review_complaint_spike"],
            }
        )

    before_competitors = set(before.get("competitors", []))
    after_competitors = set(after.get("competitors", []))
    new_entrants = sorted(after_competitors - before_competitors)
    if new_entrants:
        changes.append({"type": "new_competitor_entrant", "detail": new_entrants, "material": True})

    before_jobs = set(before.get("job_signals", []))
    after_jobs = set(after.get("job_signals", []))
    new_job_signals = sorted(after_jobs - before_jobs)
    if new_job_signals:
        changes.append({"type": "new_hiring_signal", "detail": new_job_signals, "material": True})

    material = [c for c in changes if c.get("material")]
    return {
        "changes": changes,
        "material_changes": material,
        "has_material_changes": bool(material),
    }


def refresh_project(project_id: str) -> dict[str, Any]:
    before = load_refresh_manifest(project_id)
    after = _snapshot(project_id)
    diff = compare_snapshots(before, after) if before else {"changes": [], "material_changes": [], "has_material_changes": False}
    save_refresh_manifest(project_id, after)

    entry = {
        "timestamp": utc_now_iso(),
        "project_id": project_id,
        "diff": diff,
    }
    path = change_log_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return {
        "success": True,
        "project_id": project_id,
        "has_material_changes": diff["has_material_changes"],
        "material_changes": diff["material_changes"],
        "changes": diff["changes"],
        "snapshot": after,
    }
