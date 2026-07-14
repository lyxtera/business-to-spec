"""Agentic loop sequences for business-to-spec workflows."""

from __future__ import annotations

from typing import Any

from .analyzers.assumption_mapping import build_assumption_map
from .analyzers.business_profile import build_business_profile
from .analyzers.claim_validator import validate_claims
from .analyzers.competitor_mapping import build_competitor_matrix
from .analyzers.location_model import build_location_model
from .analyzers.offer_map import build_offer_map
from .analyzers.operating_stack import build_operating_stack
from .analyzers.sector import detect_sector
from .analyzers.service_blueprint import build_service_blueprint
from .analyzers.spec_writer import generate_spec
from .analyzers.unit_economics import estimate_unit_economics
from .storage import load_project, touch_project
from .models import ProjectStatus


def _project_dict(project_id: str) -> dict[str, Any]:
    return load_project(project_id).to_dict()


def run_quick_loop(project_id: str) -> dict[str, Any]:
    project = _project_dict(project_id)
    business_type = project.get("business_type", "cafe")
    sector = detect_sector(business_type)
    build_business_profile(project_id, project)
    offer = build_offer_map(project_id)
    economics = estimate_unit_economics(project_id, business_type=business_type)
    spec = generate_spec(project_id, template=sector, include_unknowns=True)
    touch_project(project_id, status=ProjectStatus.GENERATING.value)
    return {
        "loop": "quick",
        "project_id": project_id,
        "sector": sector,
        "artifacts": ["business_profile.json", "offer_map.json", "unit_economics.json", "spec.md"],
        "offer_map": offer,
        "economics": economics.to_dict(),
        "spec": spec,
    }


def run_standard_loop(project_id: str, *, competitors: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    project = _project_dict(project_id)
    business_type = project.get("business_type", "breakfast-cafe")
    sector = detect_sector(business_type)
    build_business_profile(project_id, project)
    build_offer_map(project_id)
    build_service_blueprint(project_id, business_type=business_type)
    estimate_unit_economics(project_id, business_type=business_type)
    build_operating_stack(project_id, business_type=business_type)
    build_location_model(
        project_id,
        target_location=project.get("target_location", ""),
        business_type=business_type,
    )
    if competitors:
        build_competitor_matrix(
            project_id,
            competitors=competitors,
            target_location=project.get("target_location", ""),
            category=business_type,
        )
    generate_spec(project_id, template=sector)
    validation = validate_claims(project_id)
    touch_project(project_id, status=ProjectStatus.VALIDATING.value)
    return {"loop": "standard", "project_id": project_id, "sector": sector, "validation": validation}


def run_deep_loop(project_id: str, *, competitors: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result = run_standard_loop(project_id, competitors=competitors)
    project = _project_dict(project_id)
    business_type = project.get("business_type", "cafe")
    sector = detect_sector(business_type)
    build_assumption_map(project_id, business_type=business_type)
    generate_spec(project_id, template=sector)
    validation = validate_claims(project_id)
    touch_project(project_id, status=ProjectStatus.COMPLETE.value)
    result.update({"loop": "deep", "sector": sector, "validation": validation})
    return result


def loop_steps(depth: str) -> list[str]:
    if depth == "quick":
        return [
            "b2s_init_project",
            "collect website/menu/maps/reviews",
            "b2s_build_offer_map",
            "b2s_estimate_unit_economics",
            "b2s_generate_spec",
        ]
    if depth == "deep":
        return [
            "standard loop",
            "b2s_build_service_blueprint",
            "jobs/staffing signals",
            "permit checklist",
            "supplier/equipment model",
            "field validation checklist",
            "opening roadmap",
        ]
    if depth == "fdd_grade":
        return [
            "standard loop",
            "b2s_build_service_blueprint (frontstage + backstage)",
            "FDD-grade models: startup cost (low/base/high), site criteria, operating stack, SOPs, unit-economics scenarios",
            "b2s_field-plan (unknowns + field-validation work order)",
            "opening roadmap (9 phases)",
            "risk register + implementation work orders",
            "appendices (evidence index, assumption register, cost register, vendor quotes, role cards, checklists, menu-engineering table)",
            "b2s_gap_check_fdd_grade (must pass strict mode)",
        ]
    return [
        "b2s_init_project",
        "collect website/menu/maps/reviews/social/competitors",
        "b2s_build_offer_map",
        "b2s_build_service_blueprint",
        "b2s_estimate_unit_economics",
        "b2s_generate_spec",
        "b2s_validate_claims",
    ]
