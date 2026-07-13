"""Assumption mapping (Desirability/Viability/Feasibility) for field validation."""

from __future__ import annotations

from typing import Any

from ..models import Confidence
from ..storage import analysis_dir, write_json, write_text
from .sector import detect_sector

_SECTOR_ASSUMPTIONS: dict[str, dict[str, Any]] = {
    "cafe": {
        "desirability": [
            {
                "assumption": "Local customers will choose this breakfast/brunch occasion often enough.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Street intercepts and mystery-shop peak hours.",
            },
            {
                "assumption": "Tourist and local mix supports weekday and weekend dayparts.",
                "confidence": Confidence.WEAKLY_INFERRED.value,
                "test": "Observe customer mix across 3 weekday and 2 weekend mornings.",
            },
        ],
        "viability": [
            {
                "assumption": "Average ticket and gross margin support rent and labor in target location.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Collect menu prices and model rent quotes for 3 candidate sites.",
            },
        ],
        "feasibility": [
            {
                "assumption": "Staff can execute peak morning throughput consistently.",
                "confidence": Confidence.UNKNOWN.value,
                "test": "Peak-hour observation and prep timing study.",
            },
        ],
        "riskiest": ["Average ticket and gross margin support rent/labor", "Peak morning throughput can be sustained"],
    },
    "restaurant": {
        "desirability": [
            {
                "assumption": "Local customers will choose this dining occasion at the target price point.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Mystery-shop peak lunch/dinner and survey exit intent.",
            },
        ],
        "viability": [
            {
                "assumption": "Prime cost (food + labor) stays within target range at expected covers/night.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Supplier quotes and labor schedule for peak service.",
            },
        ],
        "feasibility": [
            {
                "assumption": "Kitchen can execute the menu within target ticket times at peak volume.",
                "confidence": Confidence.UNKNOWN.value,
                "test": "Kitchen ticket-time study during a peak service.",
            },
        ],
        "riskiest": ["Prime cost stays within target range", "Kitchen ticket times hold at peak volume"],
    },
    "retail": {
        "desirability": [
            {
                "assumption": "Local footfall converts to purchases at a viable rate for this product mix.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Footfall count vs. transaction count over a full week.",
            },
        ],
        "viability": [
            {
                "assumption": "Gross margin and inventory turns support rent and labor at expected basket size.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Wholesale pricing quotes and a 4-week sell-through pilot.",
            },
        ],
        "feasibility": [
            {
                "assumption": "Replenishment cadence keeps hero SKUs in stock without excess holding cost.",
                "confidence": Confidence.UNKNOWN.value,
                "test": "Supplier lead-time and minimum-order-quantity check.",
            },
        ],
        "riskiest": ["Footfall-to-purchase conversion rate", "Inventory turns support fixed costs"],
    },
    "local_service": {
        "desirability": [
            {
                "assumption": "Enough households/businesses in the service area will book at the target price.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Post test ads/listings and measure inquiry-to-quote conversion.",
            },
        ],
        "viability": [
            {
                "assumption": "Jobs/week at target ticket size covers labor, materials, and travel cost.",
                "confidence": Confidence.ASSUMPTION.value,
                "test": "Model 4 weeks of real bookings against materials/travel costs.",
            },
        ],
        "feasibility": [
            {
                "assumption": "Technician capacity and travel time support the target service-area radius.",
                "confidence": Confidence.UNKNOWN.value,
                "test": "Route-time study across the intended service area.",
            },
        ],
        "riskiest": ["Jobs/week covers fixed + variable cost", "Technician capacity matches service-area radius"],
    },
}


def build_assumption_map(project_id: str, *, business_type: str = "breakfast-cafe") -> dict[str, Any]:
    sector = detect_sector(business_type)
    sector_data = _SECTOR_ASSUMPTIONS.get(sector, _SECTOR_ASSUMPTIONS["cafe"])

    assumptions = {
        "sector": sector,
        "desirability": sector_data["desirability"],
        "viability": sector_data["viability"],
        "feasibility": [
            *sector_data["feasibility"],
            {
                "assumption": "Required permits and fit-out timeline are achievable.",
                "confidence": Confidence.UNKNOWN.value,
                "test": "Permit checklist with local authority or consultant.",
            },
        ],
        "riskiest_assumptions": sector_data["riskiest"],
    }
    write_json(analysis_dir(project_id) / "assumption_map.json", assumptions)
    md = ["# Assumption Map (Desirability / Viability / Feasibility)", "", f"Sector: {sector}", ""]
    for category in ("desirability", "viability", "feasibility"):
        md.append(f"## {category.title()}")
        for item in assumptions[category]:
            md.append(f"- {item['assumption']} [{item['confidence']}] — test: {item['test']}")
        md.append("")
    md.append("## Riskiest Assumptions")
    for item in assumptions["riskiest_assumptions"]:
        md.append(f"- {item}")
    write_text(analysis_dir(project_id) / "assumption_map.md", "\n".join(md))
    return assumptions
