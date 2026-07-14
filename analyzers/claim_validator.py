"""Claim validation for generated specs."""

from __future__ import annotations

import re
from typing import Any

from ..config import get_plugin_root
from ..evidence import read_evidence, summarize_evidence
from ..models import Confidence
from ..storage import load_project, outputs_dir, read_text, write_text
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


# ---------------------------------------------------------------------------
# FDD-grade non-infringement guardrails
# ---------------------------------------------------------------------------


# Trademark/brand-signals that must never be copied verbatim into the spec.
_TRADEMARK_HAZARDS = [
    "exact business name", "logo", "slogan / tagline", "trade dress",
    "proprietary recipe", "private SOP / manual", "exact menu wording",
]
_COPYRIGHT_HAZARDS = [
    "verbatim marketing copy", "photographed menu text", "proprietary training material",
    "supplier contract language", "interior design as depicted",
]
_HIDDEN_FACT_HAZARDS = [
    "rent", "lease terms", "supplier contracts", "wage rates", "true COGS",
    "exact recipes", "actual margins", "private manuals", "internal SOPs",
]


def _fdd_guardrail_lines() -> list[str]:
    """Read the guardrail list verbatim from
    references/non_infringement_guardrails.md (the same list spec_writer uses)
    so the FDD guardrail block stays consistent with the standard spec."""
    path = get_plugin_root() / "references" / "non_infringement_guardrails.md"
    lines = [ln.strip()[2:] for ln in read_text(path).splitlines()
             if ln.strip().startswith("- ")]
    return lines or [
        "Do not copy name, logo, slogan, or trade dress.",
        "Do not copy exact menu text or proprietary recipes.",
        "Do not claim affiliation with the reference business.",
        "Do not use private or confidential data.",
        "Recreate operating patterns, not protected creative expression.",
    ]


def _build_fdd_guardrails(
    project_id: str, spec_text: str | None = None
) -> dict[str, Any]:
    """FDD-grade non-infringement guardrail builder.

    Produces a structured guardrail object flagging potential trademark,
    copyright, and hidden-fact hazards. When ``spec_text`` is supplied it is
    scanned for risky verbatim reuse of reference business language; otherwise
    only the static guardrail register is emitted (used by the FDD spec
    renderer when no spec text is available yet).
    """
    project = load_project(project_id)
    reference = (project.reference_business or "").strip()
    reference_l = reference.lower()

    guardrails = _fdd_guardrail_lines()

    trademark_flags: list[dict[str, str]] = []
    copyright_flags: list[dict[str, str]] = []
    hidden_fact_flags: list[dict[str, str]] = []

    # Static register: every hazard is listed as a guardrail warning, present
    # whenever the FDD spec is generated.
    for hazard in _TRADEMARK_HAZARDS:
        trademark_flags.append({"hazard": hazard, "severity": "high",
                                 "guidance": "Recreate the pattern; never the protected expression."})
    for hazard in _COPYRIGHT_HAZARDS:
        copyright_flags.append({"hazard": hazard, "severity": "high",
                                 "guidance": "Paraphrase into category-level language; cite source, do not copy."})
    for hazard in _HIDDEN_FACT_HAZARDS:
        hidden_fact_flags.append({"hazard": hazard, "severity": "medium",
                                   "guidance": "Label ASSUMPTION / LOCAL_REQUIRED / UNKNOWN; never state as known."})

    # Dynamic scan: if spec text is provided, flag any verbatim reuse of the
    # reference business name (a trademark hazard) and any evidence-phrase
    # reuse already detected by the validators layer.
    if spec_text:
        if reference_l and reference_l in spec_text.lower():
            # Reference name appearing in spec text is expected (it is the
            # subject of deconstruction) but must not be used as the operator's
            # own brand. Flag for review rather than block.
            trademark_flags.append({
                "hazard": f"reference name '{reference}' appears in spec",
                "severity": "medium",
                "guidance": "Name must be used only to describe the reference, never as the new operator's brand.",
            })
        # Reuse detection via the shared validators helper.
        evidence_phrases = extract_phrases_from_evidence(project_id)
        copying_risks = detect_copying_risks(spec_text, evidence_phrases)
        for risk in copying_risks:
            copyright_flags.append({
                "hazard": f"verbatim phrase reuse: {risk['phrase'][:80]}",
                "severity": risk.get("severity", "high"),
                "guidance": risk.get("recommendation", "Rephrase into original wording."),
            })

    result = {
        "reference_business": reference,
        "guardrails": guardrails,
        "trademark_flags": trademark_flags,
        "copyright_flags": copyright_flags,
        "hidden_fact_flags": hidden_fact_flags,
    }

    from ..storage import analysis_dir, write_json as _wj  # noqa: E402
    _wj(analysis_dir(project_id) / "fdd_guardrails.json", result)

    md = ["# FDD-Grade Non-Infringement Guardrails", "", f"Reference: {reference}", ""]
    md.append("## Static guardrails")
    for g in guardrails:
        md.append(f"- {g}")
    md.append("")
    md.append("## Trademark flags")
    for f in trademark_flags:
        md.append(f"- [{f['severity']}] {f['hazard']} — {f['guidance']}")
    md.append("")
    md.append("## Copyright flags")
    for f in copyright_flags:
        md.append(f"- [{f['severity']}] {f['hazard']} — {f['guidance']}")
    md.append("")
    md.append("## Hidden-fact flags")
    for f in hidden_fact_flags:
        md.append(f"- [{f['severity']}] {f['hazard']} — {f['guidance']}")
    write_text(analysis_dir(project_id) / "fdd_guardrails.md", "\n".join(md))
    return result
