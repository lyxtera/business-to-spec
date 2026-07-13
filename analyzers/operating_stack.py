"""Operating stack inference for physical businesses."""

from __future__ import annotations

from typing import Any

from ..models import Confidence
from ..storage import analysis_dir, write_text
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
