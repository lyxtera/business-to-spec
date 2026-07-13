"""Claim validation for generated specs."""

from __future__ import annotations

import re
from typing import Any

from ..config import get_plugin_root
from ..evidence import read_evidence, summarize_evidence
from ..models import Confidence
from ..storage import outputs_dir, read_text, write_text
from ..validators import detect_copying_risks, detect_unmarked_numbers, extract_phrases_from_evidence

# Section order/titles are read from templates/validation_report_template.md
# (bullet list) rather than hardcoded, so that template file drives the
# report structure instead of sitting unused.
_SECTION_TITLES = {
    "score": "Score",
    "unsupported claims": "Unsupported Claims",
    "overconfident claims": "Overconfident Claims",
    "copying risks": "Copying Risks",
    "unknowns register": "Unknowns",
    "recommendations": "Recommendations",
}


def _report_section_order() -> list[str]:
    path = get_plugin_root() / "templates" / "validation_report_template.md"
    order = []
    for line in read_text(path).splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            key_text = stripped[2:].strip().lower()
            match = next((k for k in _SECTION_TITLES if key_text.startswith(k)), None)
            if match:
                order.append(match)
    return order or list(_SECTION_TITLES.keys())


def validate_claims(project_id: str) -> dict[str, Any]:
    spec_path = outputs_dir(project_id) / "spec.md"
    spec_text = read_text(spec_path)
    if not spec_text:
        return {
            "success": False,
            "error": "spec.md not found; run b2s_generate_spec first",
            "claims_checked": 0,
            "unsupported_claims": [],
            "overconfident_claims": [],
            "copying_risks": [],
            "unknowns": [],
            "score": 0,
        }

    evidence = read_evidence(project_id)
    evidence_phrases = extract_phrases_from_evidence(project_id)
    summary = summarize_evidence(project_id)

    unsupported: list[dict[str, Any]] = []
    overconfident: list[dict[str, Any]] = []
    unknowns: list[str] = []

    if summary["evidence_count"] == 0:
        unsupported.append(
            {
                "claim": "Spec generated without evidence items",
                "reason": "No evidence.jsonl entries found",
            }
        )

    for line in spec_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "[observed]" in stripped.lower() and summary["evidence_count"] == 0:
            overconfident.append({"line": stripped, "reason": "Marked observed without evidence"})
        if "[unknown]" in stripped.lower():
            unknowns.append(stripped)
        if re.search(r"\b(is|are|has|have|will)\b", stripped, re.I):
            if "assumption" not in stripped.lower() and "unknown" not in stripped.lower():
                if "inferred" not in stripped.lower() and "observed" not in stripped.lower():
                    if any(word in stripped.lower() for word in ("staff", "rent", "supplier", "layout", "permits")):
                        unsupported.append(
                            {
                                "claim": stripped[:160],
                                "reason": "Hidden operational detail without confidence label",
                            }
                        )

    copying_risks = detect_copying_risks(spec_text, evidence_phrases)
    unmarked_numbers = detect_unmarked_numbers(spec_text)
    for line in unmarked_numbers:
        overconfident.append({"line": line, "reason": "Numeric value without range/assumption label"})

    score = 100
    score -= min(40, len(unsupported) * 5)
    score -= min(30, len(overconfident) * 3)
    score -= min(30, len(copying_risks) * 5)
    score = max(0, score)

    report = {
        "success": True,
        "claims_checked": len(spec_text.splitlines()),
        "unsupported_claims": unsupported[:20],
        "overconfident_claims": overconfident[:20],
        "copying_risks": copying_risks,
        "unknowns": unknowns[:20],
        "score": score,
        "recommendations": [
            "Ensure every hidden operational claim uses inferred/assumption/unknown labels.",
            "Use ranges for all numeric models.",
            "Avoid copying exact menu or brand language from evidence.",
        ],
    }

    md = ["# Validation Report", ""]
    for section in _report_section_order():
        if section == "score":
            md.append(f"Score: {score}/100")
            md.append("")
            continue
        md.append(f"## {_SECTION_TITLES[section]}")
        if section == "unsupported claims":
            for item in report["unsupported_claims"]:
                md.append(f"- {item['claim']} — {item['reason']}")
        elif section == "overconfident claims":
            for item in report["overconfident_claims"]:
                md.append(f"- {item['line']} — {item['reason']}")
        elif section == "copying risks":
            for item in report["copying_risks"]:
                md.append(f"- {item['phrase']} ({item['severity']})")
        elif section == "unknowns register":
            for item in report["unknowns"]:
                md.append(f"- {item}")
        elif section == "recommendations":
            for item in report["recommendations"]:
                md.append(f"- {item}")
        md.append("")

    write_text(outputs_dir(project_id) / "validation_report.md", "\n".join(md).rstrip() + "\n")
    return report
