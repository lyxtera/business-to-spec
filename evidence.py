"""Evidence JSONL storage, ID sequencing, and coverage scoring."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import (
    CAFE_COVERAGE_WEIGHTS,
    COVERAGE_LABELS,
    SOURCE_TYPE_TO_COVERAGE_KEY,
    VALID_CONFIDENCE_LABELS,
    VALID_SOURCE_TYPES,
    get_plugin_root,
)
from .models import Confidence, EvidenceItem, ExtractedFact, utc_now_iso
from .storage import (
    StorageError,
    evidence_jsonl_path,
    load_project,
    outputs_dir,
    read_text,
    touch_project,
    write_text,
)


class EvidenceError(Exception):
    """Raised when evidence operations fail."""


def _counter_path(project_id: str, name: str) -> Path:
    return evidence_jsonl_path(project_id).parent / f".{name}_counter"


def _read_counter(project_id: str, name: str) -> int:
    path = _counter_path(project_id, name)
    if not path.exists():
        return 0
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except ValueError:
        return 0


def _write_counter(project_id: str, name: str, value: int) -> None:
    path = _counter_path(project_id, name)
    path.write_text(str(value), encoding="utf-8")


def _max_existing_id(project_id: str, id_prefix: str) -> int:
    """Scan evidence.jsonl for the highest existing "<prefix>_NNNNNN" id.

    Used as a floor for ID generation so a missing/reset sidecar counter
    file can never produce a duplicate ID for an existing evidence store.
    """
    path = evidence_jsonl_path(project_id)
    if not path.exists():
        return 0
    pattern = re.compile(rf'"{re.escape(id_prefix)}_(\d+)"')
    highest = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        for match in pattern.finditer(line):
            highest = max(highest, int(match.group(1)))
    return highest


def next_evidence_id(project_id: str) -> str:
    current = max(_read_counter(project_id, "evidence"), _max_existing_id(project_id, "ev"))
    next_val = current + 1
    _write_counter(project_id, "evidence", next_val)
    return f"ev_{next_val:06d}"


def next_fact_id(project_id: str) -> str:
    current = max(_read_counter(project_id, "fact"), _max_existing_id(project_id, "fact"))
    next_val = current + 1
    _write_counter(project_id, "fact", next_val)
    return f"fact_{next_val:06d}"


def validate_source_type(source_type: str) -> str:
    normalized = source_type.strip().upper()
    if normalized not in VALID_SOURCE_TYPES:
        raise EvidenceError(
            f"Invalid source_type '{source_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_SOURCE_TYPES))}"
        )
    return normalized


def validate_confidence(confidence: str) -> str:
    normalized = confidence.strip().lower()
    if normalized not in VALID_CONFIDENCE_LABELS:
        raise EvidenceError(
            f"Invalid confidence '{confidence}'. "
            f"Must be one of: {', '.join(sorted(VALID_CONFIDENCE_LABELS))}"
        )
    return normalized


def read_evidence(project_id: str) -> list[EvidenceItem]:
    path = evidence_jsonl_path(project_id)
    if not path.exists():
        return []
    items: list[EvidenceItem] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            items.append(EvidenceItem.from_dict(json.loads(line)))
        except (json.JSONDecodeError, KeyError):
            continue
    return items


def append_evidence(item: EvidenceItem) -> EvidenceItem:
    path = evidence_jsonl_path(item.project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(item.to_dict(), ensure_ascii=False) + "\n")
    touch_project(item.project_id)
    return item


def extract_first_pass_facts(
    project_id: str,
    raw_text: str,
    source_type: str,
) -> list[ExtractedFact]:
    """Lightweight deterministic first-pass fact extraction from raw text."""
    facts: list[ExtractedFact] = []
    text = (raw_text or "").strip()
    if not text:
        return facts

    # Heuristic sentence-splitting is a first-pass extraction, not a verified
    # observation of the source. Even though the raw evidence item itself may
    # be "observed" (e.g. a real webpage snapshot), the *parsed sentence* has
    # not been checked for accuracy/relevance, so it is labeled
    # strongly_inferred rather than observed. Downstream analyzers/skills
    # should re-confirm specific claims before promoting them to observed.
    fact_confidence = (
        Confidence.WEAKLY_INFERRED.value
        if source_type == "INFERRED"
        else Confidence.STRONGLY_INFERRED.value
    )

    sentences = re.split(r"(?<=[.!?])\s+", text)
    for sentence in sentences[:5]:
        snippet = sentence.strip()
        if len(snippet) < 20:
            continue
        facts.append(
            ExtractedFact(
                fact_id=next_fact_id(project_id),
                claim=snippet[:500],
                field="raw_extraction",
                evidence_quote=snippet[:200],
                confidence=fact_confidence,
                confidence_score=0.6,
            )
        )

    if not facts and len(text) >= 20:
        facts.append(
            ExtractedFact(
                fact_id=next_fact_id(project_id),
                claim=text[:500],
                field="raw_extraction",
                evidence_quote=text[:200],
                confidence=fact_confidence,
                confidence_score=0.5,
            )
        )
    return facts


def add_evidence_item(
    project_id: str,
    source_type: str,
    source_name: str = "",
    url: str = "",
    title: str = "",
    raw_text: str = "",
    raw_json: dict[str, Any] | None = None,
    extracted_facts: list[ExtractedFact] | None = None,
) -> EvidenceItem:
    try:
        load_project(project_id)
    except StorageError as exc:
        raise EvidenceError(str(exc)) from exc

    normalized_type = validate_source_type(source_type)
    ev_id = next_evidence_id(project_id)
    facts = extracted_facts
    if facts is None:
        facts = extract_first_pass_facts(project_id, raw_text, normalized_type)

    item = EvidenceItem(
        id=ev_id,
        project_id=project_id,
        source_type=normalized_type,
        source_name=source_name.strip(),
        url=url.strip(),
        title=title.strip(),
        captured_at=utc_now_iso(),
        raw_text=raw_text,
        raw_json=raw_json or {},
        extracted_facts=facts,
    )
    return append_evidence(item)


def summarize_evidence(project_id: str) -> dict[str, Any]:
    items = read_evidence(project_id)
    by_source: dict[str, int] = {}
    fact_count = 0
    for item in items:
        by_source[item.source_type] = by_source.get(item.source_type, 0) + 1
        fact_count += len(item.extracted_facts)
    coverage = calculate_coverage_score(project_id)
    return {
        "project_id": project_id,
        "evidence_count": len(items),
        "fact_count": fact_count,
        "by_source_type": by_source,
        "coverage": coverage,
        "latest_evidence_ids": [item.id for item in items[-5:]],
    }


def coverage_label(score: float) -> str:
    pct = round(score * 100)
    for low, high, label in COVERAGE_LABELS:
        if low <= pct <= high:
            return label
    return "unknown"


def calculate_coverage_score(project_id: str) -> dict[str, Any]:
    """Compute weighted evidence coverage for cafe projects (Section 10.3)."""
    items = read_evidence(project_id)
    available_keys: set[str] = set()
    for item in items:
        key = SOURCE_TYPE_TO_COVERAGE_KEY.get(item.source_type)
        if key:
            available_keys.add(key)

    total_weight = sum(CAFE_COVERAGE_WEIGHTS.values())
    available_weight = sum(
        weight for key, weight in CAFE_COVERAGE_WEIGHTS.items() if key in available_keys
    )
    score = available_weight / total_weight if total_weight else 0.0

    breakdown = {
        key: {
            "weight": weight,
            "present": key in available_keys,
        }
        for key, weight in CAFE_COVERAGE_WEIGHTS.items()
    }

    return {
        "score": round(score, 4),
        "score_pct": round(score * 100, 1),
        "label": coverage_label(score),
        "available_weight": available_weight,
        "total_weight": total_weight,
        "breakdown": breakdown,
    }


def _evidence_report_section_titles() -> list[str]:
    """Read the report section legend verbatim from
    templates/evidence_report_template.md, so that template file drives the
    generated report structure instead of sitting unused."""
    path = get_plugin_root() / "templates" / "evidence_report_template.md"
    return [ln.strip()[2:] for ln in read_text(path).splitlines() if ln.strip().startswith("- ")]


def build_evidence_report(project_id: str) -> Path:
    """Write outputs/evidence_report.md: source list, coverage breakdown, and
    facts bucketed by confidence label, structured per
    templates/evidence_report_template.md."""
    items = read_evidence(project_id)
    coverage = calculate_coverage_score(project_id)

    md = ["# Evidence Report", "", f"Project: {project_id}", ""]
    for title in _evidence_report_section_titles() or [
        "Source list with IDs and capture dates",
        "Coverage score and breakdown",
        "Observed facts",
        "Inferred facts",
        "Assumptions",
        "Unknowns",
    ]:
        md.append(f"## {title}")
        title_l = title.lower()
        if title_l.startswith("source list"):
            for item in items:
                md.append(f"- [{item.source_type}] {item.title or item.source_name or item.id} "
                           f"({item.id}, captured {item.captured_at or 'unknown'})")
        elif title_l.startswith("coverage"):
            md.append(f"- Score: {coverage['score_pct']}% ({coverage['label']})")
            for key, info in coverage["breakdown"].items():
                mark = "present" if info["present"] else "missing"
                md.append(f"- {key} (weight {info['weight']}): {mark}")
        elif title_l.startswith("observed"):
            _append_facts_by_confidence(md, items, Confidence.OBSERVED.value)
        elif title_l.startswith("inferred"):
            _append_facts_by_confidence(md, items, Confidence.STRONGLY_INFERRED.value, Confidence.WEAKLY_INFERRED.value)
        elif title_l.startswith("assumption"):
            _append_facts_by_confidence(md, items, Confidence.ASSUMPTION.value)
        elif title_l.startswith("unknown"):
            _append_facts_by_confidence(md, items, Confidence.UNKNOWN.value)
        md.append("")

    text = "\n".join(md).rstrip() + "\n"
    path = outputs_dir(project_id) / "evidence_report.md"
    write_text(path, text)
    return path


def _append_facts_by_confidence(md: list[str], items: list[EvidenceItem], *labels: str) -> None:
    found = False
    for item in items:
        for fact in item.extracted_facts:
            if fact.confidence in labels:
                found = True
                claim = fact.claim.strip().replace("\n", " ")
                if len(claim) > 140:
                    claim = claim[:137] + "..."
                md.append(f"- {claim} [{fact.fact_id}, {item.id}]")
    if not found:
        md.append("- None recorded yet.")
