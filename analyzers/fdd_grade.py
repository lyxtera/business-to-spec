"""FDD-grade assembly, gap-check, and opening-playbook generation.

Three pure-ish functions back the b2s_*_fdd_grade tools:

* assemble_fdd_grade_spec  - build an FDDGradeSpec from analyzed input, never
                             fabricating: missing labels become UNKNOWN, and
                             missing sub-models become empty lists (never
                             invented line items).
* gap_check_fdd_grade      - verify a spec (structured FDDGradeSpec or a
                             rendered 29-section markdown) for missing
                             sections/appendices and unlabeled claims, against
                             data/fdd_grade_required_sections.json.
* generate_opening_playbook - sequence SOPItems and OperatingStackItems into an
                             opening runbook; missing data surfaces as
                             UNKNOWN-labeled derived steps.

All functions are importable and side-effect free (no project IO) so they are
easy to unit test and call from tools.py.
"""

from __future__ import annotations

import json
from typing import Any

from ..config import get_plugin_root
from ..models import (
    ASSUMPTION,
    FDDGradeSpec,
    INFERRED_STRONG,
    INFERRED_WEAK,
    LOCAL_REQUIRED,
    OBSERVED,
    UNKNOWN,
    EvidenceLabel,
    OpeningPlaybook,
    OpeningPlaybookStep,
    OperatingStackItem,
    SOPItem,
    StartupCostLineItem,
    SiteCriteria,
    UnitEconomicsScenario,
)
from ..validators import detect_unmarked_numbers

_REQUIRED_SECTIONS_PATH = get_plugin_root() / "data" / "fdd_grade_required_sections.json"

# Section titles (lowercased) that are backed by a structured sub-model on
# FDDGradeSpec. Used by the structured gap check so it can report which
# model-backed sections have no data. Keys are normalized (lowercased,
# punctuation-stripped) section titles from the required-sections file.
_SECTION_TO_SUBMODEL: dict[str, str] = {
    "site selection criteria": "site_criteria",
    "operating technology stack": "operating_stack",
    "sop bundle outline": "sops",
    "startup cost model": "startup_costs",
    "revenue unit economics and breakeven scenarios": "unit_economics_scenarios",
}


def _normalize_title(title: str) -> str:
    """Lowercase and strip punctuation/whitespace for fuzzy title matching."""
    return "".join(ch for ch in title.lower() if ch.isalnum() or ch == " ").strip()


def load_required_sections() -> dict[str, Any]:
    """Load the machine-readable FDD-grade checklist.

    The canonical file (``data/fdd_grade_required_sections.json``) uses
    ``required_top_level_sections`` (ordered 29-title list) and
    ``required_appendices`` (ordered 10-title list). This normalizes that into
    the ``{"sections": [...], "appendices": [...]}`` shape the checkers consume,
    assigning section numbers and appendix letters. Falls back to a built-in
    definition if the file is missing/corrupt.
    """
    try:
        if _REQUIRED_SECTIONS_PATH.exists():
            raw = json.loads(_REQUIRED_SECTIONS_PATH.read_text(encoding="utf-8"))
        else:
            raw = {}
    except json.JSONDecodeError:
        raw = {}

    if raw.get("required_top_level_sections"):
        sections = [
            {"number": i + 1, "title": title}
            for i, title in enumerate(raw["required_top_level_sections"])
        ]
    elif raw.get("sections"):
        sections = raw["sections"]
    else:
        sections = [{"number": n, "title": f"Section {n}"} for n in range(1, 30)]

    if raw.get("required_appendices"):
        appendices = [
            {"letter": chr(65 + i), "title": title}
            for i, title in enumerate(raw["required_appendices"])
        ]
    elif raw.get("appendices"):
        appendices = raw["appendices"]
    else:
        appendices = [{"letter": chr(65 + i), "title": f"Appendix {chr(65 + i)}"} for i in range(10)]

    return {"sections": sections, "appendices": appendices}


# Labels that count as "known" for coverage math (anything else is a gap).
_CONFIDENT_LABELS = {
    EvidenceLabel.OBSERVED.value,
    EvidenceLabel.INFERRED_STRONG.value,
    EvidenceLabel.INFERRED_WEAK.value,
}


def _valid_label(label: str | None) -> str:
    """Return a valid EvidenceLabel value, defaulting to UNKNOWN.

    Accepts enum members, bare constants, and raw strings; anything empty,
    ``None``, or not in the known set collapses to UNKNOWN rather than being
    silently trusted.
    """
    if label is None:
        return UNKNOWN.value
    value = str(label).strip().lower()
    known = {e.value for e in EvidenceLabel}
    return value if value in known else UNKNOWN.value


def _coerce_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _label_field(item: Any, field_name: str = "evidence_label") -> str:
    """Read an evidence_label from a dataclass or dict item."""
    if isinstance(item, dict):
        return _valid_label(item.get(field_name))
    return _valid_label(getattr(item, field_name, None))


def _summarize_evidence(labels: list[str]) -> dict[str, int]:
    summary: dict[str, int] = {label.value: 0 for label in EvidenceLabel}
    for lab in labels:
        key = _valid_label(lab)
        summary[key] = summary.get(key, 0) + 1
    return summary


def _coverage_pct(summary: dict[str, int]) -> float:
    total = sum(summary.values())
    if total == 0:
        return 0.0
    known = sum(count for label, count in summary.items() if label in _CONFIDENT_LABELS)
    return round(100.0 * known / total, 1)


def assemble_fdd_grade_spec(analysis: dict[str, Any]) -> FDDGradeSpec:
    """Assemble an FDDGradeSpec from an analyzed-input dict.

    ``analysis`` may carry any of: startup_costs, site_criteria,
    operating_stack, sops, unit_economics_scenarios (each a list of dataclass
    instances or dicts), plus reference_business / business_type / project_id /
    spec_id / generated_at for metadata.

    Missing labels default to UNKNOWN; missing sub-models become empty lists;
    nothing is invented. ``coverage_pct`` and ``evidence_summary`` are computed
    from the labels actually present.
    """
    analysis = analysis or {}

    startup_costs = [
        c if isinstance(c, StartupCostLineItem) else StartupCostLineItem.from_dict(c)
        for c in _coerce_list(analysis.get("startup_costs"))
    ]
    site_criteria = [
        c if isinstance(c, SiteCriteria) else SiteCriteria.from_dict(c)
        for c in _coerce_list(analysis.get("site_criteria"))
    ]
    operating_stack = [
        c if isinstance(c, OperatingStackItem) else OperatingStackItem.from_dict(c)
        for c in _coerce_list(analysis.get("operating_stack"))
    ]
    sops = [
        c if isinstance(c, SOPItem) else SOPItem.from_dict(c)
        for c in _coerce_list(analysis.get("sops"))
    ]
    scenarios = [
        c if isinstance(c, UnitEconomicsScenario) else UnitEconomicsScenario.from_dict(c)
        for c in _coerce_list(analysis.get("unit_economics_scenarios"))
    ]

    # Normalize labels on every item (dataclasses were constructed with a
    # default; ensure any empty/None label becomes UNKNOWN).
    for item in (*startup_costs, *site_criteria, *operating_stack, *sops, *scenarios):
        item.evidence_label = _valid_label(item.evidence_label)

    all_labels: list[str] = []
    all_labels += [c.evidence_label for c in startup_costs]
    all_labels += [c.evidence_label for c in site_criteria]
    all_labels += [c.evidence_label for c in operating_stack]
    all_labels += [c.evidence_label for c in sops]
    all_labels += [c.evidence_label for c in scenarios]
    summary = _summarize_evidence(all_labels)

    unknowns: list[str] = []
    if not startup_costs:
        unknowns.append("startup_costs: no line items supplied")
    if not site_criteria:
        unknowns.append("site_criteria: no criteria supplied")
    if not operating_stack:
        unknowns.append("operating_stack: no systems supplied")
    if not sops:
        unknowns.append("sops: no procedures supplied")
    if not scenarios:
        unknowns.append("unit_economics_scenarios: no scenarios supplied")

    return FDDGradeSpec(
        spec_id=analysis.get("spec_id") or "fdd-spec-unknown",
        project_id=analysis.get("project_id") or "unknown",
        reference_business=analysis.get("reference_business", "") or "",
        business_type=analysis.get("business_type", "") or "",
        generated_at=analysis.get("generated_at", "") or "",
        startup_costs=startup_costs,
        site_criteria=site_criteria,
        operating_stack=operating_stack,
        sops=sops,
        unit_economics_scenarios=scenarios,
        coverage_pct=_coverage_pct(summary),
        unknowns=unknowns,
        evidence_summary=summary,
    )


# ---------------------------------------------------------------------------
# 2. Gap check
# ---------------------------------------------------------------------------


def _check_text(text: str) -> dict[str, Any]:
    """Gap-check a rendered 29-section FDD-grade markdown document."""
    required = load_required_sections()
    lower = text.lower()

    # Section presence: a section is present if its "N. Title" header or a
    # header containing its title substring appears.
    missing_sections: list[dict[str, Any]] = []
    for sec in required.get("sections", []):
        number = sec["number"]
        title = sec["title"]
        present = False
        # Match "## <number>. <title...>" anywhere, or the bare title phrase.
        if f"{number}. {title.lower()}" in lower:
            present = True
        elif title.lower() in lower:
            present = True
        if not present:
            missing_sections.append({"number": number, "title": title})

    # Appendix presence: "## 29. Appendices" plus sub-headers "A. Title" etc.
    missing_appendices: list[dict[str, Any]] = []
    has_appendix_header = "appendices" in lower
    for app in required.get("appendices", []):
        letter = app["letter"]
        title = app["title"]
        if has_appendix_header and (f"{letter}. {title.lower()}" in lower or title.lower() in lower):
            continue
        missing_appendices.append({"letter": letter, "title": title})

    # Unlabeled claims: numeric lines without a confidence label bracket.
    unlabeled_claims: list[str] = detect_unmarked_numbers(text)
    # Also flag confidence-looking phrases with no bracket label.
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if any(tok in stripped.lower() for tok in ("assumption", "unknown", "observed", "inferred", "local_required")):
            continue
        if "[" not in stripped and "]" not in stripped:
            if any(w in stripped.lower() for w in ("rent", "staff", "supplier", "wage", "margin", "cogs")):
                if stripped not in unlabeled_claims:
                    unlabeled_claims.append(stripped[:160])

    label_counts: dict[str, int] = {}
    for label in (e.value for e in EvidenceLabel):
        label_counts[label] = lower.count(f"[{label}]") + lower.count(f"[{label.replace('_', ' ')}]")

    passed = not missing_sections and not missing_appendices and not unlabeled_claims
    return {
        "passed": passed,
        "checked_as": "markdown",
        "missing_sections": missing_sections,
        "missing_appendices": missing_appendices,
        "unlabeled_claims": unlabeled_claims[:50],
        "label_counts": label_counts,
        "required_section_count": len(required.get("sections", [])),
        "required_appendix_count": len(required.get("appendices", [])),
    }


def _check_structured(spec: FDDGradeSpec | dict[str, Any]) -> dict[str, Any]:
    """Gap-check a structured FDDGradeSpec (or its to_dict)."""
    required = load_required_sections()
    if isinstance(spec, FDDGradeSpec):
        data = spec.to_dict()
    else:
        data = spec or {}

    submodel_keys = {
        "startup_costs": data.get("startup_costs", []),
        "site_criteria": data.get("site_criteria", []),
        "operating_stack": data.get("operating_stack", []),
        "sops": data.get("sops", []),
        "unit_economics_scenarios": data.get("unit_economics_scenarios", []),
    }

    # Missing model-backed sections (sub-list empty). Map each required
    # section's normalized title to its backing sub-model key.
    missing_sections: list[dict[str, Any]] = []
    for sec in required.get("sections", []):
        sub = _SECTION_TO_SUBMODEL.get(_normalize_title(sec["title"]))
        if sub is None:
            # Narrative sections are not representable in the structured model;
            # they are validated against the rendered markdown, not here.
            continue
        if not submodel_keys.get(sub):
            missing_sections.append({"number": sec["number"], "title": sec["title"]})

    # Narrative sections that the structured model cannot verify.
    narrative_sections: list[int] = [
        s["number"] for s in required.get("sections", [])
        if _SECTION_TO_SUBMODEL.get(_normalize_title(s["title"])) is None
    ]

    # Unlabeled claims: any item in a sub-list lacking a valid label.
    unlabeled_claims: list[str] = []
    for key, items in submodel_keys.items():
        for item in items:
            label = _label_field(item)
            if label == UNKNOWN.value:
                ident = (
                    item.get("item_id") or item.get("sop_id") or item.get("scenario_id")
                    if isinstance(item, dict)
                    else getattr(item, "item_id", None) or getattr(item, "sop_id", None)
                    or getattr(item, "scenario_id", None)
                )
                unlabeled_claims.append(f"{key}:{ident} has no evidence label")

    # Appendix presence can't be verified from structured data.
    missing_appendices = [
        {"letter": a["letter"], "title": a["title"]}
        for a in required.get("appendices", [])
    ]

    passed = not missing_sections and not unlabeled_claims
    return {
        "passed": passed,
        "checked_as": "structured",
        "missing_sections": missing_sections,
        "narrative_sections_not_verifiable": narrative_sections,
        "missing_appendices": missing_appendices,
        "appendices_note": "Appendices are validated against the rendered markdown, not the structured model.",
        "unlabeled_claims": unlabeled_claims[:50],
        "label_counts": data.get("evidence_summary", {}),
        "required_section_count": len(required.get("sections", [])),
        "required_appendix_count": len(required.get("appendices", [])),
    }


def gap_check_fdd_grade(spec: FDDGradeSpec | dict[str, Any] | str) -> dict[str, Any]:
    """Check a spec for missing sections/appendices and unlabeled claims.

    Accepts:
      * a rendered markdown string -> full section/appendix/label check,
      * an FDDGradeSpec or its to_dict -> structured sub-model check.

    Returns a structured result with ``passed`` plus lists of what failed.
    """
    if isinstance(spec, str):
        return _check_text(spec)
    return _check_structured(spec)


# ---------------------------------------------------------------------------
# 3. Opening playbook
# ---------------------------------------------------------------------------

_PHASE_ORDER = [
    "Stand up operating systems",
    "Opening-day procedures",
    "Daily operations",
    "Weekly operations",
    "Recurring / as-needed",
    "Closing procedures",
]


def _resolve_phase(sop: SOPItem) -> str:
    title = (sop.title or "").lower()
    if "open" in title:
        return "Opening-day procedures"
    if "clos" in title:
        return "Closing procedures"
    freq = (sop.frequency or "as_needed").lower()
    if freq == "daily":
        return "Daily operations"
    if freq == "weekly":
        return "Weekly operations"
    return "Recurring / as-needed"


def generate_opening_playbook(
    sops: list[SOPItem],
    operating_stack: list[OperatingStackItem],
    *,
    playbook_id: str = "fdd-playbook-unknown",
    project_id: str = "unknown",
    reference_business: str = "",
    business_type: str = "",
    generated_at: str = "",
) -> OpeningPlaybook:
    """Sequence SOPs and the operating stack into an opening runbook.

    Missing data is never fabricated: if both inputs are empty, a single
    UNKNOWN-labeled derived step records that no SOP/stack data was supplied.
    Every step carries the source item's evidence label (defaulting to
    UNKNOWN), so operators can see how confident each procedure is.
    """
    sops = sops or []
    operating_stack = operating_stack or []

    steps: list[OpeningPlaybookStep] = []
    seq = 0

    # Phase 1: stand up operating systems (required first).
    for item in operating_stack:
        seq += 1
        label = _valid_label(item.evidence_label)
        steps.append(
            OpeningPlaybookStep(
                step_id=f"sys-{item.item_id}",
                phase="Stand up operating systems",
                title=f"Stand up: {item.name or item.category}",
                detail=item.function or "Configure and test this system before opening.",
                sequence=seq,
                source_type="operating_stack",
                source_ref=item.item_id,
                owner_role="manager",
                checklist=[
                    f"Provision {item.name or item.category}",
                    "Configure settings and accounts",
                    "Run an end-to-end test transaction",
                ],
                evidence_label=label,
            )
        )

    # Remaining phases from SOPs.
    for sop in sops:
        seq += 1
        label = _valid_label(sop.evidence_label)
        steps.append(
            OpeningPlaybookStep(
                step_id=f"sop-{sop.sop_id}",
                phase=_resolve_phase(sop),
                title=sop.title or sop.area,
                detail=f"Area: {sop.area}. {sop.frequency} procedure.",
                sequence=seq,
                source_type="sop",
                source_ref=sop.sop_id,
                owner_role=sop.owner_role or "staff",
                checklist=list(sop.steps),
                evidence_label=label,
            )
        )

    if not steps:
        steps.append(
            OpeningPlaybookStep(
                step_id="derived-no-data",
                phase="Stand up operating systems",
                title="No SOP or operating-stack data supplied",
                detail="Provide SOPItems and OperatingStackItems to populate the opening runbook.",
                sequence=1,
                source_type="derived",
                owner_role="manager",
                checklist=[],
                evidence_label=UNKNOWN.value,
            )
        )

    # Stable ordering: phase order, then sequence.
    phase_rank = {p: i for i, p in enumerate(_PHASE_ORDER)}
    steps.sort(key=lambda s: (phase_rank.get(s.phase, 99), s.sequence))

    labels = [s.evidence_label for s in steps]
    summary = _summarize_evidence(labels)
    unknowns = [s.step_id for s in steps if s.evidence_label == UNKNOWN.value]

    return OpeningPlaybook(
        playbook_id=playbook_id,
        project_id=project_id,
        reference_business=reference_business,
        business_type=business_type,
        generated_at=generated_at,
        phases=_PHASE_ORDER,
        steps=steps,
        coverage_pct=_coverage_pct(summary),
        unknowns=unknowns,
        evidence_summary=summary,
    )
