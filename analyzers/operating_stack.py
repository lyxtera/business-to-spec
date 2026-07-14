"""Operating stack inference for physical businesses."""

from __future__ import annotations

from typing import Any

from ..models import (
    ASSUMPTION,
    Confidence,
    INFERRED_WEAK,
    OperatingStackItem,
)
from ..storage import analysis_dir, write_json, write_text
from .sector import detect_sector, sector_equipment

# Base systems every sector needs; sector-specific systems are appended below.
_BASE_SYSTEMS = ["POS", "payment terminal", "inventory tracking"]
_SECTOR_SYSTEMS: dict[str, list[str]] = {
    "cafe": ["kitchen printer or KDS", "loyalty/QR ordering"],
    "restaurant": ["kitchen printer or KDS", "reservation system"],
    "retail": ["barcode scanner", "e-commerce/click-and-collect sync"],
    "local_service": ["booking/scheduling system", "dispatch/routing tool"],
}


def build_operating_stack(project_id: str, *, business_type: str = "breakfast-cafe") -> dict[str, Any]:
    sector = detect_sector(business_type)
    equipment = sector_equipment(sector)

    stack = {
        "sector": sector,
        "front_of_house": equipment.get("front_of_house", []),
        "back_of_house": equipment.get("back_of_house", []),
        "systems": _BASE_SYSTEMS + _SECTOR_SYSTEMS.get(sector, []),
        "staffing_roles": equipment.get("staffing_roles", []),
        "confidence": Confidence.WEAKLY_INFERRED.value,
    }

    md = ["# Operating Stack", "", f"Sector: {sector}", ""]
    for section in ("front_of_house", "back_of_house", "systems", "staffing_roles"):
        md.append(f"## {section.replace('_', ' ').title()}")
        for item in stack.get(section, []):
            md.append(f"- {item} [{stack['confidence']}]")
        md.append("")
    write_text(analysis_dir(project_id) / "operating_stack.md", "\n".join(md))
    return stack


# ---------------------------------------------------------------------------
# FDD-grade operating-stack model
# ---------------------------------------------------------------------------


# Generic cost ranges (one-time / monthly, in sector currency) per system
# category. Amounts are ASSUMPTION/INFERRED_WEAK unless observed; exact SaaS
# pricing is LOCAL_REQUIRED because it depends on local plans and headcount.
_SYSTEM_COSTS: dict[str, tuple[list[float], list[float], str, str]] = {
    "POS": ([0.0, 0.0], [0.0, 120000.0], "point_of_sale", INFERRED_WEAK.value),
    "payment terminal": ([1500000.0, 6000000.0], [0.0, 0.0], "payments", INFERRED_WEAK.value),
    "inventory tracking": ([0.0, 0.0], [0.0, 500000.0], "inventory", INFERRED_WEAK.value),
    "kitchen printer or KDS": ([3000000.0, 12000000.0], [0.0, 0.0], "kitchen_display", INFERRED_WEAK.value),
    "loyalty/QR ordering": ([2000000.0, 8000000.0], [0.0, 1000000.0], "loyalty", ASSUMPTION.value),
    "reservation system": ([0.0, 0.0], [0.0, 800000.0], "reservations", ASSUMPTION.value),
    "barcode scanner": ([1000000.0, 4000000.0], [0.0, 0.0], "point_of_sale", INFERRED_WEAK.value),
    "e-commerce/click-and-collect sync": ([0.0, 0.0], [0.0, 1200000.0], "ecommerce", ASSUMPTION.value),
    "booking/scheduling system": ([0.0, 0.0], [0.0, 800000.0], "booking", ASSUMPTION.value),
    "dispatch/routing tool": ([0.0, 0.0], [0.0, 600000.0], "dispatch", ASSUMPTION.value),
}


def build_operating_stack_fdd(
    project_id: str, *, business_type: str = "breakfast-cafe"
) -> list[OperatingStackItem]:
    """FDD-grade operating-stack builder.

    Emits a list[OperatingStackItem] — one per required system — each with a
    one-time / monthly cost range and an EvidenceLabel. Costs are generic
    benchmark ranges; exact SaaS/quotes are flagged LOCAL_REQUIRED.
    """
    sector = detect_sector(business_type)
    systems = _BASE_SYSTEMS + _SECTOR_SYSTEMS.get(sector, [])

    items: list[OperatingStackItem] = []
    for idx, system in enumerate(systems):
        one_time, monthly, category, label = _SYSTEM_COSTS.get(
            system, ([0.0, 0.0], [0.0, 500000.0], "other", INFERRED_WEAK.value)
        )
        items.append(
            OperatingStackItem(
                item_id=f"os_{idx + 1:02d}",
                category=category,
                name=system,
                function=f"Required {category} system for {sector} operations",
                one_time_cost_range=list(one_time),
                monthly_cost_range=list(monthly),
                required=True,
                evidence_label=label,
                notes="Exact vendor pricing is LOCAL_REQUIRED; ranges are generic benchmarks"
                if label in (INFERRED_WEAK.value, ASSUMPTION.value)
                else "",
            )
        )

    payload = {"sector": sector, "operating_stack": [i.to_dict() for i in items]}
    write_json(analysis_dir(project_id) / "operating_stack_fdd.json", payload)

    md = ["# FDD-Grade Operating Stack", "", f"Sector: {sector}", ""]
    md.append("| System | Category | One-time | Monthly | Label |")
    md.append("| --- | --- | --- | --- | --- |")
    for i in items:
        md.append(
            f"| {i.name} | {i.category} | {i.one_time_cost_range} | "
            f"{i.monthly_cost_range} | {i.evidence_label} |"
        )
    write_text(analysis_dir(project_id) / "operating_stack_fdd.md", "\n".join(md))
    return items
