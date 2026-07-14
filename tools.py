"""Hermes tool handlers, hooks, and slash commands for business-to-spec."""

from __future__ import annotations

import json
import logging
import shlex
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import evidence as evidence_layer
from .adapters import available_adapters, fetch_with_adapters
from .adapters.interactive import collection_checklist, human_prompt_for_category
from .adapters.menus import strip_html
from .adapters.reviews import normalize_reviews
from .analyzers.assumption_mapping import build_assumption_map
from .analyzers.business_profile import build_business_profile
from .analyzers.claim_validator import validate_claims as run_validate_claims
from .analyzers.competitor_mapping import build_competitor_matrix as run_build_competitor_matrix
from .analyzers.location_model import build_location_model
from .analyzers.menu_engineering import (
    classify_kasavana_matrix,
    extract_menu_items,
    load_menu_items,
    save_menu_items,
    sync_menu_review_mentions,
)
from .analyzers.offer_map import build_offer_map as run_build_offer_map
from .analyzers.operating_stack import build_operating_stack
from .analyzers.retail_catalog import extract_product_catalog
from .analyzers.review_mining import mine_reviews as run_mine_reviews, save_review_analysis
from .analyzers.field_checklist import build_field_checklist, field_checklist_categories
from .analyzers.sector import detect_sector
from .analyzers.service_blueprint import build_service_blueprint as run_build_service_blueprint
from .analyzers.fdd_grade import (
    assemble_fdd_grade_spec as run_assemble_fdd_grade_spec,
    gap_check_fdd_grade as run_gap_check_fdd_grade,
    generate_opening_playbook as run_generate_opening_playbook,
)
from .analyzers.spec_writer import generate_spec as run_generate_spec
from .analyzers.spec_writer import generate_fdd_grade_spec as run_generate_fdd_grade_spec
from .analyzers.unit_economics import estimate_unit_economics as run_estimate_unit_economics
from .analyzers.unit_economics import estimate_unit_economics_fdd as run_estimate_unit_economics_fdd
from .analyzers.claim_validator import _build_fdd_guardrails as run_build_fdd_guardrails
from .config import VALID_DEPTHS
from .evidence import read_evidence
from .models import ProjectStatus, SOPItem, OperatingStackItem
from .orchestrator import loop_steps, run_quick_loop
from .refresh import refresh_project
from .storage import (
    StorageError,
    analysis_dir,
    audit_log_path,
    create_project,
    get_active_project,
    get_project_dir,
    load_project,
    normalized_dir,
    outputs_dir,
    project_exists,
    read_json,
    read_text,
    touch_project,
    write_text,
)

logger = logging.getLogger(__name__)

# Set by register() for slash-command dispatch.
_dispatch_tool: Callable[[str, dict], str] | None = None


def _json_dumps(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _success(**kwargs: Any) -> str:
    return _json_dumps({"success": True, **kwargs})


def _error(message: str, **kwargs: Any) -> str:
    return _json_dumps({"success": False, "error": message, **kwargs})


def _require_project(project_id: str) -> tuple[dict[str, Any] | None, Any]:
    if not project_id:
        return _error("project_id is required"), None
    try:
        if not project_exists(project_id):
            return _error(f"Project not found: {project_id}"), None
        return None, load_project(project_id)
    except StorageError as exc:
        return _error(str(exc)), None


def init_project(args: dict, **kwargs: Any) -> str:
    try:
        reference_business = (args.get("reference_business") or "").strip()
        business_type = (args.get("business_type") or "").strip()
        if not reference_business:
            return _error("reference_business is required")
        if not business_type:
            return _error("business_type is required")

        depth = (args.get("depth") or "standard").strip().lower()
        if depth not in VALID_DEPTHS:
            return _error(f"depth must be one of: {', '.join(sorted(VALID_DEPTHS))}")

        project = create_project(
            reference_business=reference_business,
            business_type=business_type,
            reference_location=(args.get("reference_location") or "").strip(),
            target_location=(args.get("target_location") or "").strip(),
            reference_urls=args.get("reference_urls") or [],
            depth=depth,
        )
        project_dir = str(get_project_dir(project.project_id))
        return _success(
            project_id=project.project_id,
            project_dir=project_dir,
            project=project.to_dict(),
            coverage=evidence_layer.calculate_coverage_score(project.project_id),
            next_steps=[
                "Try Hermes web/search/browser tools first for website, menu, "
                "maps, and reviews.",
                "If a source can't be fetched automatically (no browser tool, no "
                "adapter key, or the fetch fails), ask the user directly - see "
                "b2s_import_web_snapshot's `human_prompt` field or run "
                "/b2s collect for the exact question per source category.",
                f"Store every answer via b2s_add_evidence for project {project.project_id}.",
                "Run /b2s collect to see the full collection checklist with "
                "human-in-the-loop questions.",
            ],
        )
    except StorageError as exc:
        return _error(str(exc))
    except Exception as exc:
        logger.exception("init_project failed")
        return _error(f"Unexpected error: {exc}")


def add_evidence(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        source_type = (args.get("source_type") or "").strip()
        if not project_id:
            return _error("project_id is required")
        if not source_type:
            return _error("source_type is required")

        err, _ = _require_project(project_id)
        if err:
            return err

        item = evidence_layer.add_evidence_item(
            project_id=project_id,
            source_type=source_type,
            source_name=args.get("source_name") or "",
            url=args.get("url") or "",
            title=args.get("title") or "",
            raw_text=args.get("raw_text") or "",
            raw_json=args.get("raw_json"),
        )
        summary = evidence_layer.summarize_evidence(project_id)
        return _success(
            evidence_id=item.id,
            evidence=item.to_dict(),
            extracted_facts=[f.to_dict() for f in item.extracted_facts],
            summary=summary,
        )
    except evidence_layer.EvidenceError as exc:
        return _error(str(exc))
    except Exception as exc:
        logger.exception("add_evidence failed")
        return _error(f"Unexpected error: {exc}")


def import_web_snapshot(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        html_or_text = args.get("html_or_text") or ""
        url = args.get("url") or ""
        if not project_id:
            return _error("project_id is required")

        err, project = _require_project(project_id)
        if err:
            return err

        hint = (args.get("source_hint") or "unknown").lower()
        source_map = {
            "website": "WEBSITE",
            "menu": "MENU",
            "review": "REVIEW",
            "jobs": "JOB",
            "press": "PRESS",
            "social": "SOCIAL",
            "unknown": "WEBSITE",
        }

        content = html_or_text
        adapter_info = None
        if not content and url:
            fetch_result = fetch_with_adapters(
                url, preferred=args.get("adapter", ""), source_hint=hint
            )
            adapter_info = fetch_result
            if fetch_result.get("success"):
                content = fetch_result.get("content") or ""
            elif not fetch_result.get("content"):
                return _error(
                    fetch_result.get("error", "Could not fetch URL"),
                    available_adapters=available_adapters(),
                    human_prompt=fetch_result.get(
                        "human_prompt", human_prompt_for_category(hint)
                    ),
                )

        if not content:
            return _error(
                "html_or_text is required (or provide a fetchable url with adapter configured)",
                human_prompt=human_prompt_for_category(hint),
            )

        if "<" in content and ">" in content:
            content = strip_html(content)

        item = evidence_layer.add_evidence_item(
            project_id=project_id,
            source_type=source_map.get(hint, "WEBSITE"),
            source_name="web_snapshot",
            url=url,
            title=f"Web snapshot ({hint})",
            raw_text=content,
        )
        build_business_profile(project_id, project.to_dict())
        return _success(evidence_id=item.id, evidence=item.to_dict(), adapter=adapter_info)
    except (evidence_layer.EvidenceError, StorageError) as exc:
        return _error(str(exc))
    except Exception as exc:
        logger.exception("import_web_snapshot failed")
        return _error(f"Unexpected error: {exc}")


def extract_menu(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err

        text = args.get("text") or ""
        source_ids = args.get("source_evidence_ids") or []
        if not text and source_ids:
            chunks = []
            for item in read_evidence(project_id):
                if item.id in source_ids:
                    chunks.append(item.raw_text)
            text = "\n".join(chunks)
        if not text:
            return _error("text or source_evidence_ids with content is required")

        business_type = args.get("business_type") or project.business_type
        sector = detect_sector(business_type)
        if sector == "retail":
            # Retail storefronts get a product-category/SKU architecture
            # (basket roles, markup-based margin) instead of a food menu.
            result = extract_product_catalog(
                text,
                currency_hint=args.get("currency_hint") or "",
                source_ids=source_ids,
            )
        else:
            result = extract_menu_items(
                text,
                currency_hint=args.get("currency_hint") or "",
                business_type=business_type,
                source_ids=source_ids,
            )
        path = save_menu_items(project_id, result)
        return _success(
            project_id=project_id,
            sector=sector,
            menu_items=[i.to_dict() for i in result["items"]],
            categories=result["categories"],
            price_bands=result["price_bands"],
            hero_items=result["hero_items"],
            uncertainties=result["uncertainties"],
            output_path=str(path),
        )
    except Exception as exc:
        logger.exception("extract_menu failed")
        return _error(f"Unexpected error: {exc}")


def mine_reviews(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err

        reviews = normalize_reviews(args.get("reviews") or [])
        if not reviews:
            return _error("reviews array is required")

        menu_data = load_menu_items(project_id)
        menu_items = menu_data.get("items", [])
        menu_names = [i.name for i in menu_items]
        result = run_mine_reviews(
            reviews,
            business_type=args.get("business_type") or project.business_type,
            menu_names=menu_names,
        )
        save_review_analysis(project_id, result)

        kasavana = {"classified": False}
        if menu_items:
            sync_menu_review_mentions(menu_items, result.get("product_mentions", []))
            save_menu_items(project_id, {**menu_data, "items": menu_items})
            kasavana = classify_kasavana_matrix(menu_items)

        return _success(project_id=project_id, analysis=result, kasavana_matrix=kasavana)
    except Exception as exc:
        logger.exception("mine_reviews failed")
        return _error(f"Unexpected error: {exc}")


def build_competitor_matrix(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err

        competitors = args.get("competitors") or []
        if not competitors:
            return _error("competitors array is required")

        matrix = run_build_competitor_matrix(
            project_id,
            competitors=competitors,
            target_location=args.get("target_location") or project.target_location,
            category=args.get("category") or project.business_type,
        )
        return _success(project_id=project_id, competitor_matrix=matrix)
    except Exception as exc:
        logger.exception("build_competitor_matrix failed")
        return _error(f"Unexpected error: {exc}")


def build_offer_map(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, _ = _require_project(project_id)
        if err:
            return err
        offer_map = run_build_offer_map(project_id)
        return _success(project_id=project_id, offer_map=offer_map)
    except Exception as exc:
        logger.exception("build_offer_map failed")
        return _error(f"Unexpected error: {exc}")


def build_service_blueprint(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err
        blueprint = run_build_service_blueprint(
            project_id,
            business_type=args.get("business_type") or project.business_type,
        )
        return _success(project_id=project_id, service_blueprint=blueprint)
    except Exception as exc:
        logger.exception("build_service_blueprint failed")
        return _error(f"Unexpected error: {exc}")


def estimate_unit_economics(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err

        overrides = {
            k: args[k]
            for k in (
                "average_ticket_range",
                "daily_orders_range",
                "food_cost_pct_range",
                "beverage_cost_pct_range",
                "labor_cost_pct_range",
                "rent_monthly_range",
                "other_fixed_monthly_range",
                "seat_count_range",
                "square_feet_range",
                "gross_margin_range",
                "basket_size_range",
                "inventory_turns_range",
                "jobs_per_week_range",
                "service_area_radius_km_range",
                "avg_travel_time_minutes_range",
            )
            if k in args and args[k]
        }
        model = run_estimate_unit_economics(
            project_id,
            business_type=args.get("business_type") or project.business_type,
            currency=args.get("currency") or "",
            overrides=overrides or None,
        )
        return _success(project_id=project_id, unit_economics=model.to_dict())
    except Exception as exc:
        logger.exception("estimate_unit_economics failed")
        return _error(f"Unexpected error: {exc}")


def generate_spec(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err

        build_business_profile(project_id, project.to_dict())
        build_operating_stack(project_id, business_type=project.business_type)
        build_location_model(
            project_id,
            target_location=project.target_location,
            business_type=project.business_type,
        )
        build_assumption_map(project_id, business_type=project.business_type)

        template = args.get("template") or detect_sector(project.business_type)
        result = run_generate_spec(
            project_id,
            template=template,
            include_citations=bool(args.get("include_citations", True)),
            include_unknowns=bool(args.get("include_unknowns", True)),
            non_infringing_mode=bool(args.get("non_infringing_mode", True)),
        )
        touch_project(project_id, status=ProjectStatus.GENERATING.value)
        return _success(project_id=project_id, **result)
    except Exception as exc:
        logger.exception("generate_spec failed")
        return _error(f"Unexpected error: {exc}")


def validate_claims(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, _ = _require_project(project_id)
        if err:
            return err
        report = run_validate_claims(project_id)
        if report.get("success"):
            touch_project(project_id, status=ProjectStatus.VALIDATING.value)
        return _json_dumps(report)
    except Exception as exc:
        logger.exception("validate_claims failed")
        return _error(f"Unexpected error: {exc}")


def _write_unit_economics_csv(project_id: str) -> Path | None:
    """CSV export of the unit-economics ranges (plan.md V1 export scope)."""
    econ_path = analysis_dir(project_id) / "unit_economics.json"
    econ = read_json(econ_path, None)
    if not econ:
        return None
    range_fields = [k for k, v in econ.items() if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)]
    lines = ["metric,low,high"]
    for field_name in range_fields:
        low, high = econ[field_name]
        lines.append(f"{field_name},{low},{high}")
    csv_path = outputs_dir(project_id) / "unit_economics.csv"
    write_text(csv_path, "\n".join(lines) + "\n")
    return csv_path


def export_project(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        err, project = _require_project(project_id)
        if err:
            return err

        spec_path = outputs_dir(project_id) / "spec.md"
        if not spec_path.exists():
            generate_spec({"project_id": project_id})

        validation_path = outputs_dir(project_id) / "validation_report.md"
        if not validation_path.exists():
            validate_claims({"project_id": project_id})

        evidence_path = get_project_dir(project_id) / "evidence.jsonl"
        if not evidence_path.exists():
            evidence_path.write_text("", encoding="utf-8")

        evidence_report_path = evidence_layer.build_evidence_report(project_id)

        profile = read_json(normalized_dir(project_id) / "business_profile.json", {}) or {}
        sector = profile.get("sector") or detect_sector(project.business_type)
        checklist = build_field_checklist(sector)
        categories = field_checklist_categories()
        field_path = outputs_dir(project_id) / "field_research_checklist.md"
        legend = "\n".join(f"- {c}" for c in categories)
        items = "\n".join(f"- {c}" for c in checklist)
        write_text(
            field_path,
            "# Field Research Checklist\n\n"
            f"Covers: {sector}\n\n"
            "## Checklist categories\n\n"
            f"{legend}\n\n"
            "## Sector-specific tasks\n\n"
            f"{items}\n",
        )

        exported = {
            "spec.md": str(spec_path),
            "evidence.jsonl": str(evidence_path),
            "evidence_report.md": str(evidence_report_path),
            "validation_report.md": str(validation_path),
            "field_research_checklist.md": str(field_path),
        }

        formats = [str(f).lower() for f in (args.get("formats") or [])]
        if "csv" in formats:
            csv_path = _write_unit_economics_csv(project_id)
            if csv_path:
                exported["unit_economics.csv"] = str(csv_path)

        touch_project(project_id, status=ProjectStatus.COMPLETE.value)
        return _success(
            project_id=project_id,
            sector=sector,
            exported=exported,
            reference_business=project.reference_business,
        )
    except Exception as exc:
        logger.exception("export_project failed")
        return _error(f"Unexpected error: {exc}")


def generate_fdd_grade_spec(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        if not project_id:
            return _error("project_id is required")
        analysis = dict(args)
        analysis["project_id"] = project_id
        spec = run_assemble_fdd_grade_spec(analysis)
        return _success(
            project_id=project_id,
            spec=spec.to_dict(),
            coverage_pct=spec.coverage_pct,
            evidence_summary=spec.evidence_summary,
            unknowns=spec.unknowns,
        )
    except Exception as exc:
        logger.exception("generate_fdd_grade_spec failed")
        return _error(f"Unexpected error: {exc}")


def build_fdd_models(args: dict, **kwargs: Any) -> str:
    """Run the seven upgraded FDD-grade analyzers end-to-end and assemble a
    populated FDDGradeSpec (startup costs, site criteria, operating stack,
    SOPs, low/base/high scenarios) with evidence labels, coverage, and
    non-infringement guardrails. Writes the structured JSON + 29-section
    markdown sidecars."""
    try:
        project_id = (args.get("project_id") or "").strip()
        if not project_id:
            return _error("project_id is required")
        err, project = _require_project(project_id)
        if err:
            return err
        business_type = args.get("business_type") or project.business_type
        target_location = args.get("target_location") or project.target_location
        spec = run_generate_fdd_grade_spec(
            project_id,
            business_type=business_type,
            target_location=target_location,
            include_guardrails=bool(args.get("include_guardrails", True)),
        )
        return _success(
            project_id=project_id,
            spec=spec.to_dict(),
            coverage_pct=spec.coverage_pct,
            evidence_summary=spec.evidence_summary,
            unknowns=spec.unknowns,
            spec_path=str(outputs_dir(project_id) / "fdd_grade_spec.md"),
            json_path=str(analysis_dir(project_id) / "fdd_grade_spec.json"),
        )
    except Exception as exc:
        logger.exception("build_fdd_models failed")
        return _error(f"Unexpected error: {exc}")


def estimate_unit_economics_fdd(args: dict, **kwargs: Any) -> str:
    """FDD-grade unit economics: startup-cost line items (low/base/high) plus
    low/base/high unit-economics scenarios, each evidence-labeled."""
    try:
        project_id = (args.get("project_id") or "").strip()
        if not project_id:
            return _error("project_id is required")
        err, project = _require_project(project_id)
        if err:
            return err
        business_type = args.get("business_type") or project.business_type
        result = run_estimate_unit_economics_fdd(
            project_id,
            business_type=business_type,
            currency=args.get("currency") or "",
        )
        return _success(
            project_id=project_id,
            currency=result["currency"],
            startup_costs=[c.to_dict() for c in result["startup_costs"]],
            scenarios=[s.to_dict() for s in result["scenarios"]],
            json_path=str(analysis_dir(project_id) / "unit_economics_fdd.json"),
        )
    except Exception as exc:
        logger.exception("estimate_unit_economics_fdd failed")
        return _error(f"Unexpected error: {exc}")


def build_fdd_guardrails(args: dict, **kwargs: Any) -> str:
    """FDD-grade non-infringement guardrails: structured trademark / copyright
    / hidden-fact hazard register plus any dynamic verbatim-reuse flags."""
    try:
        project_id = (args.get("project_id") or "").strip()
        if not project_id:
            return _error("project_id is required")
        result = run_build_fdd_guardrails(project_id)
        return _success(
            project_id=project_id,
            reference_business=result["reference_business"],
            trademark_flags=result["trademark_flags"],
            copyright_flags=result["copyright_flags"],
            hidden_fact_flags=result["hidden_fact_flags"],
            json_path=str(analysis_dir(project_id) / "fdd_guardrails.json"),
        )
    except Exception as exc:
        logger.exception("build_fdd_guardrails failed")
        return _error(f"Unexpected error: {exc}")


def gap_check_fdd_grade(args: dict, **kwargs: Any) -> str:
    try:
        spec = args.get("spec")
        if spec is None:
            return _error("spec is required (markdown string or FDDGradeSpec object)")
        result = run_gap_check_fdd_grade(spec)
        return _success(**result)
    except Exception as exc:
        logger.exception("gap_check_fdd_grade failed")
        return _error(f"Unexpected error: {exc}")


def generate_opening_playbook(args: dict, **kwargs: Any) -> str:
    try:
        project_id = (args.get("project_id") or "").strip()
        if not project_id:
            return _error("project_id is required")

        sops = [SOPItem.from_dict(s) if isinstance(s, dict) else s
                for s in (args.get("sops") or [])]
        stack = [OperatingStackItem.from_dict(s) if isinstance(s, dict) else s
                 for s in (args.get("operating_stack") or [])]

        playbook = run_generate_opening_playbook(
            sops=sops,
            operating_stack=stack,
            playbook_id=args.get("playbook_id") or f"fdd-playbook-{project_id}",
            project_id=project_id,
            reference_business=args.get("reference_business", "") or "",
            business_type=args.get("business_type", "") or "",
            generated_at=args.get("generated_at", "") or "",
        )
        return _success(
            project_id=project_id,
            playbook=playbook.to_dict(),
            coverage_pct=playbook.coverage_pct,
            evidence_summary=playbook.evidence_summary,
            unknowns=playbook.unknowns,
        )
    except Exception as exc:
        logger.exception("generate_opening_playbook failed")
        return _error(f"Unexpected error: {exc}")


def inject_active_project_context(
    session_id: str = "",
    user_message: str = "",
    conversation_history: list | None = None,
    is_first_turn: bool = False,
    model: str = "",
    platform: str = "",
    **kwargs: Any,
) -> dict[str, str] | None:
    """pre_llm_call hook: inject active project context if one exists."""
    try:
        project = get_active_project()
        if not project:
            return None
        coverage = evidence_layer.calculate_coverage_score(project.project_id)
        context = (
            f"[business-to-spec active project]\n"
            f"project_id: {project.project_id}\n"
            f"reference: {project.reference_business}\n"
            f"type: {project.business_type}\n"
            f"status: {project.status}\n"
            f"coverage: {coverage['score_pct']}% ({coverage['label']})"
        )
        return {"context": context}
    except Exception:
        logger.exception("inject_active_project_context failed")
        return None


def audit_tool_call(
    tool_name: str,
    args: dict,
    result: str,
    task_id: str = "",
    duration_ms: int = 0,
    **kwargs: Any,
) -> None:
    """post_tool_call hook: append audit log for b2s_* tool calls."""
    if not tool_name.startswith("b2s_"):
        return
    try:
        project_id = (args or {}).get("project_id")
        if not project_id:
            active = get_active_project()
            project_id = active.project_id if active else None
        if not project_id or not project_exists(project_id):
            return
        log_path = audit_log_path(project_id)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).isoformat()
        line = (
            f"{ts}\ttool={tool_name}\ttask_id={task_id}\t"
            f"duration_ms={duration_ms}\targs_keys={list((args or {}).keys())}\n"
        )
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        logger.exception("audit_tool_call failed")


def _parse_flag_args(tokens: list[str]) -> dict[str, str]:
    """Parse --key value pairs from token list."""
    flags: dict[str, str] = {}
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.startswith("--"):
            key = tok[2:].replace("-", "_")
            if i + 1 < len(tokens) and not tokens[i + 1].startswith("--"):
                flags[key] = tokens[i + 1]
                i += 2
                continue
            flags[key] = "true"
        i += 1
    return flags


def _help_text() -> str:
    return (
        "Business-to-Spec commands:\n"
        "  /b2s help\n"
        "  /b2s start \"Reference Business\" --type breakfast-cafe "
        "--reference-location \"City\" --target-location \"City\"\n"
        "  /b2s quick \"Reference Business\" --type cafe --location \"City\"\n"
        "  /b2s spec \"Reference Business\" --type cafe --target \"City\" --depth standard\n"
        "  /b2s collect <project_id> --sources website,menu,reviews\n"
        "  /b2s audit <project_id>\n"
        "  /b2s refresh <project_id>\n"
        "  /b2s field-plan <project_id>"
    )


def _init_and_run_depth_loop(init_args: dict[str, Any]) -> str:
    """Shared implementation for /b2s quick and /b2s spec: initialize the
    project, then actually drive orchestrator.py by depth mode instead of
    just returning the raw init_project result.

    - depth=quick: there is no evidence-collection phase, so immediately
      run orchestrator.run_quick_loop to produce a fast, assumption-heavy
      spec from sector defaults.
    - depth=standard/deep: evidence collection requires real web/human
      steps the slash command can't perform synchronously, so return the
      concrete next-step loop (orchestrator.loop_steps) instead of
      generating a spec from zero evidence.
    """
    init_result = (
        _dispatch_tool("b2s_init_project", init_args) if _dispatch_tool else init_project(init_args)
    )
    try:
        parsed = json.loads(init_result)
    except json.JSONDecodeError:
        return init_result
    if not parsed.get("success"):
        return init_result

    project_id = parsed["project_id"]
    depth = init_args.get("depth", "standard")

    if depth == "quick":
        try:
            loop_result = run_quick_loop(project_id)
        except Exception as exc:
            logger.exception("run_quick_loop failed")
            return _error(f"Project {project_id} created, but the quick loop failed: {exc}")
        spec = loop_result.get("spec", {})
        coverage = spec.get("coverage", {})
        return (
            f"Project {project_id} created and quick spec generated "
            f"(sector: {loop_result.get('sector')}).\n"
            f"Spec: {spec.get('spec_path')}\n"
            f"Evidence coverage: {coverage.get('score_pct', 0)}% ({coverage.get('label', 'unknown')}) "
            "- quick mode skips evidence collection, so this spec is assumption-heavy by design.\n"
            f"Run /b2s collect {project_id} and /b2s audit {project_id} to strengthen it with real evidence."
        )

    steps = loop_steps(depth)
    steps_text = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(steps))
    return (
        f"Project {project_id} created (depth={depth}).\n"
        f"This depth requires real evidence collection before generating a spec:\n{steps_text}\n\n"
        f"Start with /b2s collect {project_id} for the human-in-the-loop collection checklist. "
        "Once evidence is in place, call b2s_generate_spec (or b2s_export_project for the full pack)."
    )


def handle_b2s_command(raw_args: str) -> str:
    """Slash command handler: parse raw_args and route to tools."""
    try:
        tokens = shlex.split(raw_args or "")
        if not tokens or tokens[0] in {"help", "-h", "--help"}:
            return _help_text()

        subcommand = tokens[0].lower()
        rest = tokens[1:]
        flags = _parse_flag_args(rest)
        positional = [t for t in rest if not t.startswith("--") and t not in flags.values()]

        if subcommand == "start":
            name = positional[0] if positional else flags.get("name", "")
            if not name:
                return "Usage: /b2s start \"Reference Business\" --type breakfast-cafe ..."
            init_args = {
                "reference_business": name,
                "business_type": flags.get("type", "cafe"),
                "reference_location": flags.get("reference_location", ""),
                "target_location": flags.get("target_location", ""),
                "depth": flags.get("depth", "standard"),
            }
            if _dispatch_tool:
                return _dispatch_tool("b2s_init_project", init_args)
            return init_project(init_args)

        if subcommand == "quick":
            name = positional[0] if positional else ""
            if not name:
                return "Usage: /b2s quick \"Reference Business\" --type cafe --location \"City\""
            init_args = {
                "reference_business": name,
                "business_type": flags.get("type", "cafe"),
                "reference_location": flags.get("location", ""),
                "target_location": flags.get("location", ""),
                "depth": "quick",
            }
            return _init_and_run_depth_loop(init_args)

        if subcommand == "spec":
            name = positional[0] if positional else ""
            if not name:
                return (
                    "Usage: /b2s spec \"Reference Business\" --type cafe "
                    "--target \"City\" --depth standard"
                )
            init_args = {
                "reference_business": name,
                "business_type": flags.get("type", "cafe"),
                "reference_location": flags.get("reference_location", flags.get("location", "")),
                "target_location": flags.get("target", flags.get("target_location", "")),
                "depth": flags.get("depth", "standard"),
            }
            return _init_and_run_depth_loop(init_args)

        if subcommand == "collect":
            project_id = positional[0] if positional else ""
            if not project_id:
                return "Usage: /b2s collect <project_id> --sources website,menu,reviews"
            err, _ = _require_project(project_id)
            if err:
                return err
            sources = (flags.get("sources") or "website,menu,reviews,competitors").split(",")
            checklist_items = collection_checklist(sources)
            checklist = "\n".join(
                f"- [ ] {c['category']}: {c['ask_user']}" for c in checklist_items
            )
            summary = evidence_layer.summarize_evidence(project_id)
            return (
                f"Collection plan for {project_id}:\n{checklist}\n\n"
                f"Current coverage: {summary['coverage']['score_pct']}% "
                f"({summary['coverage']['label']})\n"
                "For each item: try Hermes web/search tools first; if that isn't "
                "possible or comes back empty, ask the user the question above, then "
                "store the answer with b2s_add_evidence / b2s_import_web_snapshot."
            )

        if subcommand == "audit":
            project_id = positional[0] if positional else ""
            if not project_id:
                return "Usage: /b2s audit <project_id>"
            if _dispatch_tool:
                return _dispatch_tool("b2s_validate_claims", {"project_id": project_id})
            return validate_claims({"project_id": project_id})

        if subcommand == "refresh":
            project_id = positional[0] if positional else ""
            if not project_id:
                return "Usage: /b2s refresh <project_id>"
            err, _ = _require_project(project_id)
            if err:
                return err
            result = refresh_project(project_id)
            if result.get("has_material_changes"):
                return (
                    f"Refresh complete for {project_id}. Material changes detected:\n"
                    + "\n".join(f"- {c['type']}: {c['detail']}" for c in result["material_changes"])
                )
            return f"Refresh complete for {project_id}. No material changes detected."

        if subcommand == "field-plan":
            project_id = positional[0] if positional else ""
            if not project_id:
                return "Usage: /b2s field-plan <project_id>"
            err, project = _require_project(project_id)
            if err:
                return err
            build_assumption_map(project_id, business_type=project.business_type)
            export_result = json.loads(export_project({"project_id": project_id}))
            checklist = export_result.get("exported", {}).get("field_research_checklist.md", "")
            return f"Field validation checklist written to {checklist}"

        return f"Unknown subcommand: {subcommand}\n\n{_help_text()}"
    except Exception as exc:
        logger.exception("handle_b2s_command failed")
        return f"Error: {exc}\n\n{_help_text()}"
