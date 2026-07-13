"""Location and site criteria model."""

from __future__ import annotations

from typing import Any

from ..models import Confidence
from ..storage import analysis_dir, write_text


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
