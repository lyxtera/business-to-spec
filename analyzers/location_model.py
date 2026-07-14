"""Location and site criteria model."""

from __future__ import annotations

from typing import Any

from ..models import (
    ASSUMPTION,
    Confidence,
    INFERRED_STRONG,
    INFERRED_WEAK,
    LOCAL_REQUIRED,
    SiteCriteria,
)
from ..storage import analysis_dir, write_json, write_text


def build_location_model(
    project_id: str,
    *,
    target_location: str = "",
    business_type: str = "breakfast-cafe",
) -> dict[str, Any]:
    model = {
        "target_location": target_location,
        "trade_area_type": "mixed local and tourist" if target_location else "unknown",
        "neighbor_anchors": ["Residential streets", "Retail clusters", "Transit or tourist footfall"],
        "visibility_requirements": "Street frontage with morning foot traffic",
        "access_parking_transit": "Walk-in and scooter parking preferred; car parking optional",
        "seating_capacity_requirements": "25-60 seats for cafe format",
        "site_risks": [
            "Morning traffic congestion affecting grab-and-go",
            "Rent escalation in tourist districts",
            "Limited BOH space for hot line throughput",
        ],
        "confidence": Confidence.WEAKLY_INFERRED.value if target_location else Confidence.UNKNOWN.value,
    }

    md = ["# Location Model", "", f"Target: {target_location}", ""]
    for key, value in model.items():
        if key in {"target_location", "confidence"}:
            continue
        md.append(f"## {key.replace('_', ' ').title()}")
        if isinstance(value, list):
            for item in value:
                md.append(f"- {item}")
        else:
            md.append(f"{value} [{model['confidence']}]")
        md.append("")
    write_text(analysis_dir(project_id) / "location_model.md", "\n".join(md))
    return model


# ---------------------------------------------------------------------------
# FDD-grade site-criteria model
# ---------------------------------------------------------------------------


# Each criterion: (name, requirement, min, max, unit, weight, label).
# Weights sum to ~1.0 across criteria. Target-market traits are INFERRED_* /
# ASSUMPTION; jurisdiction-specific traits are LOCAL_REQUIRED; any observed
# reference trait is OBSERVED.
_SITE_CRITERIA: list[tuple[str, str, float, float, str, float, str]] = [
    ("trade_area_type", "Mixed residential + tourist footfall", 0.0, 0.0, "", 0.10, INFERRED_STRONG.value),
    ("target_customer_flow", "Morning commuters + weekend tourists", 0.0, 0.0, "", 0.10, INFERRED_WEAK.value),
    ("required_frontage", "Visible street frontage, window line", 4.0, 12.0, "meters", 0.12, INFERRED_WEAK.value),
    ("seating_capacity", "Seats to support peak daypart", 25.0, 60.0, "seats", 0.14, ASSUMPTION.value),
    ("kitchen_boh_space", "Dry/cold/freezer + prep + dish area", 15.0, 50.0, "sqm", 0.12, ASSUMPTION.value),
    ("parking_transit", "Walk-in + scooter parking; transit nearby", 0.0, 0.0, "", 0.08, INFERRED_WEAK.value),
    ("visibility", "Unobstructed signage sightlines", 0.0, 0.0, "", 0.08, INFERRED_WEAK.value),
    ("utility_needs", "3-phase power, water, drainage, gas", 0.0, 0.0, "", 0.06, LOCAL_REQUIRED.value),
    ("zoning_permit_flags", "F&B allowed, extraction, outdoor seating", 0.0, 0.0, "", 0.10, LOCAL_REQUIRED.value),
    ("rent_ceiling", "Max rent as % of projected revenue", 0.08, 0.18, "pct_revenue", 0.10, LOCAL_REQUIRED.value),
]


def build_location_model_fdd(
    project_id: str,
    *,
    target_location: str = "",
    business_type: str = "breakfast-cafe",
) -> list[SiteCriteria]:
    """FDD-grade site-criteria builder.

    Emits a list[SiteCriteria] — one per site dimension — with numeric
    min/max ranges where applicable, a 0..1 weight, and an EvidenceLabel.
    Target-market traits are inferred/assumption; jurisdiction rules are
    LOCAL_REQUIRED; known reference traits would be OBSERVED.
    """
    sector = (business_type or "cafe").split("-")[0]
    criteria: list[SiteCriteria] = []
    for idx, (name, requirement, lo, hi, unit, weight, label) in enumerate(_SITE_CRITERIA):
        criteria.append(
            SiteCriteria(
                criterion_id=f"sc_{idx + 1:02d}",
                name=name,
                description=f"{sector.title()} site dimension",
                requirement=requirement,
                min_value=lo,
                max_value=hi,
                unit=unit,
                weight=weight,
                evidence_label=label,
                notes="Confirm against local listings and a site visit"
                if label == LOCAL_REQUIRED.value
                else "Generic benchmark; validate against reference and target market",
            )
        )

    payload = {"target_location": target_location, "site_criteria": [c.to_dict() for c in criteria]}
    write_json(analysis_dir(project_id) / "location_model_fdd.json", payload)

    md = ["# FDD-Grade Site Criteria", "", f"Target: {target_location}", ""]
    md.append("| Criterion | Requirement | Min | Max | Unit | Weight | Label |")
    md.append("| --- | --- | --- | --- | --- | --- | --- |")
    for c in criteria:
        md.append(
            f"| {c.name} | {c.requirement} | {c.min_value} | {c.max_value} | "
            f"{c.unit} | {c.weight} | {c.evidence_label} |"
        )
    write_text(analysis_dir(project_id) / "location_model_fdd.md", "\n".join(md))
    return criteria
