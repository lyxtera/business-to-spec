"""Validation helpers for claims, confidence, and non-infringement."""

from __future__ import annotations

import re
from typing import Any

from .config import VALID_CONFIDENCE_LABELS
from .evidence import read_evidence


def is_valid_confidence(label: str) -> bool:
    return label.strip().lower() in VALID_CONFIDENCE_LABELS


def extract_phrases_from_evidence(project_id: str, min_length: int = 20) -> set[str]:
    phrases: set[str] = set()
    for item in read_evidence(project_id):
        text = (item.raw_text or "").strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            snippet = sentence.strip()
            if len(snippet) >= min_length:
                phrases.add(snippet.lower())
    return phrases


def detect_copying_risks(spec_text: str, evidence_phrases: set[str]) -> list[dict[str, Any]]:
    risks: list[dict[str, Any]] = []
    spec_lower = spec_text.lower()
    for phrase in sorted(evidence_phrases, key=len, reverse=True)[:200]:
        if len(phrase) < 30:
            continue
        if phrase in spec_lower:
            risks.append(
                {
                    "type": "exact_phrase_reuse",
                    "phrase": phrase[:120],
                    "severity": "high",
                    "recommendation": "Rephrase into category-level language; do not copy source text.",
                }
            )
    return risks[:20]


_DAY_RANGE_PATTERN = re.compile(r"\b\d{1,3}\s*-\s*\d{1,3}\s+days\b", re.I)


def detect_unmarked_numbers(spec_text: str) -> list[str]:
    issues: list[str] = []
    for line in spec_text.splitlines():
        stripped = line.strip()
        # Markdown headers (e.g. "## 10. Physical layout") are structural,
        # not claims, and must never be flagged as unmarked numeric claims.
        if not stripped or stripped.startswith("#"):
            continue
        if _DAY_RANGE_PATTERN.search(stripped):
            continue
        # Self-computed meta-stats (evidence coverage %) are not claims
        # about the reference business and carry their own label elsewhere.
        if "coverage" in stripped.lower() and "%" in stripped:
            continue
        if re.search(r"\b\d{2,}\b", stripped) and "[" not in stripped and "range" not in stripped.lower():
            if any(word in stripped.lower() for word in ("assumption", "unknown", "observed", "inferred")):
                continue
            issues.append(stripped[:160])
    return issues[:15]
