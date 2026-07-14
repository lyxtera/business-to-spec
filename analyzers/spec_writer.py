"""Spec generation from project artifacts.

Builds the full 20-section spec described in templates/spec_template.md and
plan.md sec. 11. Section titles are read from the template file itself (so
templates/ stops being orphaned), content is sector-aware (cafe/restaurant/
retail/local_service each get a different Business Model Canvas, offer
section, staffing model, supplier/merchandising model, and unit-economics
narrative), and the fact registers / non-infringement guardrails are pulled
from real project data and references/non_infringement_guardrails.md rather
than hardcoded placeholder strings.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..config import get_plugin_root
from ..evidence import (
    calculate_coverage_score,
    read_evidence,
    summarize_evidence,
)
from ..models import (
    ASSUMPTION,
    Confidence,
    EvidenceItem,
    FDDGradeSpec,
    INFERRED_STRONG,
    INFERRED_WEAK,
    LOCAL_REQUIRED,
    OBSERVED,
    OperatingStackItem,
    SiteCriteria,
    SOPItem,
    StartupCostLineItem,
    UNKNOWN,
    UnitEconomicsScenario,
    utc_now_iso,
)
from ..storage import (
    analysis_dir,
    load_project,
    normalized_dir,
    outputs_dir,
    read_json,
    read_text,
    write_json,
    write_text,
)
from .field_checklist import build_field_checklist
from .sector import detect_sector

_TEMPLATE_FOR_SECTOR = {
    "cafe": "cafe_spec_template.md",
    "restaurant": "restaurant_spec_template.md",
    "retail": "retail_spec_template.md",
    "local_service": "local_service_spec_template.md",
    "general": "spec_template.md",
}

_SECTION_NUMBER_RE = re.compile(r"^(\d+)\.\s+(.+)$")


def _template_path(template: str) -> Path:
    name = _TEMPLATE_FOR_SECTOR.get(template, "spec_template.md")
    return get_plugin_root() / "templates" / name


def _section_titles() -> dict[int, str]:
    """Parse the numbered section list out of templates/spec_template.md so
    the spec's headers are driven by the template file instead of being
    duplicated/hardcoded here."""
    path = get_plugin_root() / "templates" / "spec_template.md"
    titles: dict[int, str] = {}
    for line in read_text(path).splitlines():
        match = _SECTION_NUMBER_RE.match(line.strip())
        if match:
            titles[int(match.group(1))] = match.group(2).strip()
    return titles or {i: f"Section {i}" for i in range(1, 21)}


def _sector_emphasis_notes(sector: str) -> list[str]:
    """Pull the sector-specific emphasis bullets out of the sector's own
    template file (e.g. templates/cafe_spec_template.md), so that file is
    actually read by the code instead of sitting unused."""
    path = _template_path(sector)
    notes = []
    for line in read_text(path).splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            notes.append(stripped[2:])
    return notes


def _opening_roadmap_lines() -> list[str]:
    """Read the roadmap phase bullets verbatim from
    templates/opening_roadmap_template.md instead of duplicating them
    hardcoded in two places (spec section 17 and the standalone file)."""
    path = get_plugin_root() / "templates" / "opening_roadmap_template.md"
    lines = [ln.strip()[2:] for ln in read_text(path).splitlines() if ln.strip().startswith("- ")]
    return lines or [
        "0-30 days: validation and site shortlist",
        "31-60 days: design, menu/catalog architecture, suppliers, permits",
        "61-90 days: fit-out, hiring, SOPs",
        "91-120 days: soft launch",
        "121-180 days: optimization",
    ]


def _guardrail_lines() -> list[str]:
    """Read the guardrail list verbatim from
    references/non_infringement_guardrails.md instead of a hardcoded
    (and previously shorter/inconsistent) inline list."""
    path = get_plugin_root() / "references" / "non_infringement_guardrails.md"
    lines = []
    for line in read_text(path).splitlines():
        stripped = line.strip()
        if re.match(r"^\d+\.\s+", stripped):
            lines.append(re.sub(r"^\d+\.\s+", "", stripped))
    return lines


def _fact_registers(evidence_items: list[EvidenceItem]) -> dict[str, list[str]]:
    """Bucket every extracted fact across all evidence by confidence label,
    with ev_*/fact_* citations, instead of static placeholder bullets."""
    buckets: dict[str, list[str]] = {
        Confidence.OBSERVED.value: [],
        Confidence.STRONGLY_INFERRED.value: [],
        Confidence.WEAKLY_INFERRED.value: [],
        Confidence.ASSUMPTION.value: [],
        Confidence.UNKNOWN.value: [],
    }
    for item in evidence_items:
        for fact in item.extracted_facts:
            bucket = buckets.setdefault(fact.confidence, [])
            claim = fact.claim.strip().replace("\n", " ")
            if len(claim) > 140:
                claim = claim[:137] + "..."
            bucket.append(f"{claim} [{fact.fact_id}, {item.id}]")
    return buckets


def _business_model_canvas(sector: str, profile: dict[str, Any]) -> list[str]:
    occasions = ", ".join(profile.get("customer_occasions", [])) or "not yet observed"
    if sector == "restaurant":
        return [
            f"- Customer segments: {occasions}",
            "- Value propositions: consistent food quality, service speed matched to daypart, atmosphere",
            "- Channels: dine-in, takeaway, reservation platforms, delivery apps (if observed)",
            "- Revenue streams: food and beverage sales, private events (if applicable)",
            "- Key resources: kitchen team, dining room team, location, supplier relationships",
            "- Key activities: menu execution, table management, food safety, quality control",
            "- Key partners: food/beverage suppliers, delivery platforms, reservation systems",
            "- Cost structure: prime cost (food+labor), rent, utilities, delivery commissions",
        ]
    if sector == "retail":
        return [
            f"- Customer segments: {occasions}",
            "- Value propositions: curated product selection, in-store experience, convenience",
            "- Channels: in-store, click-and-collect/e-commerce (if observed)",
            "- Revenue streams: product sales, possibly loyalty/membership",
            "- Key resources: inventory, store location/fixtures, store team",
            "- Key activities: merchandising, inventory management, customer service",
            "- Key partners: wholesalers/suppliers, logistics/fulfillment",
            "- Cost structure: cost of goods sold (wholesale), rent, labor, shrink/markdowns",
        ]
    if sector == "local_service":
        return [
            f"- Customer segments: {occasions}",
            "- Value propositions: reliability, expertise, response time, transparent pricing",
            "- Channels: website/booking page, phone, referral, marketplace listings",
            "- Revenue streams: per-job service fees, possibly maintenance/subscription plans",
            "- Key resources: technician team, vehicles/equipment, booking/dispatch system",
            "- Key activities: quoting, scheduling, service delivery, follow-up",
            "- Key partners: parts/materials suppliers, insurance, subcontractors (if applicable)",
            "- Cost structure: labor, materials, vehicle/travel costs, insurance, marketing",
        ]
    return [
        f"- Customer segments: {occasions}",
        "- Value propositions: reliable breakfast/brunch, quality coffee, comfortable service",
        "- Channels: dine-in, takeaway, maps/social discovery",
        "- Revenue streams: food and beverage sales, add-ons, potential retail beans",
        "- Key resources: location, barista/kitchen team, suppliers, equipment",
        "- Key activities: prep, service, inventory, quality control",
        "- Key partners: coffee/roastery suppliers, delivery platforms (optional)",
        "- Cost structure: COGS, labor, rent, utilities, packaging",
    ]


def _menu_or_catalog_section(sector: str, menu: dict[str, Any]) -> str:
    items = menu.get("items", [])
    lines: list[str] = []
    if sector == "retail":
        lines.append(f"- Product categories: {', '.join(menu.get('categories', [])) or 'unknown'}")
        lines.append(f"- Anchor/hero SKUs: {', '.join(menu.get('hero_items', [])) or 'unknown'}")
        lines.append(f"- Price bands: {menu.get('price_bands', {})}")
        roles = {}
        for i in items:
            role = i.get("role") if isinstance(i, dict) else getattr(i, "role", "")
            roles[role] = roles.get(role, 0) + 1
        if roles:
            lines.append(f"- Basket-role mix (SKU count): {roles} [{Confidence.STRONGLY_INFERRED.value}]")
        return "\n".join(lines)

    lines.append(f"- Categories: {', '.join(menu.get('categories', [])) or 'unknown'}")
    lines.append(f"- Hero items: {', '.join(menu.get('hero_items', [])) or 'unknown'}")
    lines.append(f"- Price bands: {menu.get('price_bands', {})}")
    quadrant_counts: dict[str, int] = {}
    for i in items:
        quadrant = i.get("kasavana_quadrant") if isinstance(i, dict) else getattr(i, "kasavana_quadrant", "")
        if quadrant:
            quadrant_counts[quadrant] = quadrant_counts.get(quadrant, 0) + 1
    if quadrant_counts and quadrant_counts.get("unclassified", 0) < len(items):
        lines.append(
            f"- Kasavana menu-engineering mix (star/plowhorse/puzzle/dog): {quadrant_counts} "
            f"[{Confidence.STRONGLY_INFERRED.value}]"
        )
    else:
        lines.append(
            "- Kasavana menu-engineering classification: not yet available; run b2s_mine_reviews to "
            f"populate popularity signal [{Confidence.UNKNOWN.value}]"
        )
    return "\n".join(lines)


def _staffing_section(sector: str, profile: dict[str, Any]) -> str:
    if sector == "restaurant":
        r_type = profile.get("restaurant_type") or "casual"
        return (
            f"- Restaurant sub-type: {r_type} [{profile.get('restaurant_type_confidence', Confidence.UNKNOWN.value)}]\n"
            "- Host/greeter, server(s), bartender (if licensed), line cooks, sous chef, dishwasher, manager\n"
            f"- Peak-service coverage (lunch/dinner) is the primary staffing constraint [{Confidence.ASSUMPTION.value}]"
        )
    if sector == "retail":
        return (
            "- Store associate(s), visual merchandiser, store manager\n"
            f"- Weekend/peak-footfall coverage is the primary staffing constraint [{Confidence.ASSUMPTION.value}]"
        )
    if sector == "local_service":
        return (
            "- Technician(s)/operator, dispatcher/scheduler, customer support, owner-operator\n"
            f"- Technician utilization and travel time between jobs drive staffing needs [{Confidence.ASSUMPTION.value}]"
        )
    return (
        "- Shift lead, barista, line cook, cashier/server, prep, utility\n"
        f"- Peak-hour coverage is the primary staffing constraint [{Confidence.ASSUMPTION.value}]"
    )


def _supplier_or_merchandising_section(sector: str) -> str:
    if sector == "restaurant":
        return (
            "- Proteins, produce, dry goods, beverage program, packaging\n"
            f"- Ordering cadence, par levels, and spoilage controls must be validated on-site [{Confidence.UNKNOWN.value}]"
        )
    if sector == "retail":
        return (
            "- Wholesale/vendor relationships, minimum order quantities, replenishment cadence\n"
            f"- Actual vendor terms and inventory turns must be validated on-site [{Confidence.UNKNOWN.value}]"
        )
    if sector == "local_service":
        return (
            "- Parts/materials suppliers, vehicle/equipment maintenance, insurance and licensing renewals\n"
            f"- Actual per-job materials cost variance must be validated on-site [{Confidence.UNKNOWN.value}]"
        )
    return (
        "- Coffee, dairy, produce, bakery, packaging\n"
        f"- Ordering cadence and spoilage controls must be validated on-site [{Confidence.UNKNOWN.value}]"
    )


def _unit_economics_narrative(sector: str, econ: dict[str, Any]) -> str:
    lines = [f"- Currency: {econ.get('currency', 'unknown')}"]
    lines.append(f"- Average ticket range: {econ.get('average_ticket_range', [0, 0])}")
    if sector == "local_service":
        lines.append(f"- Jobs per week range: {econ.get('jobs_per_week_range', [0, 0])}")
        lines.append(f"- Service-area radius (km) range: {econ.get('service_area_radius_km_range', [0, 0])}")
        lines.append(f"- Avg travel time (min) range: {econ.get('avg_travel_time_minutes_range', [0, 0])}")
        lines.append(f"- Break-even jobs/week range: {econ.get('break_even_daily_sales_range', [0, 0])}")
    else:
        lines.append(f"- Daily orders/transactions range: {econ.get('daily_orders_range', [0, 0])}")
        lines.append(f"- Break-even daily sales range: {econ.get('break_even_daily_sales_range', [0, 0])}")
        if sector == "retail":
            lines.append(f"- Basket size range: {econ.get('basket_size_range', [0, 0])}")
            lines.append(f"- Inventory turns range: {econ.get('inventory_turns_range', [0, 0])}")
        else:
            lines.append(f"- Food cost % range: {econ.get('food_cost_pct_range', [0, 0])}")
            lines.append(f"- Beverage cost % range: {econ.get('beverage_cost_pct_range', [0, 0])}")
            lines.append(f"- Seat count range: {econ.get('seat_count_range', [0, 0])}")
    lines.append(f"- Gross margin range: {econ.get('gross_margin_range', [0, 0])}")
    lines.append(f"- Labor cost % range: {econ.get('labor_cost_pct_range', [0, 0])}")
    if any(econ.get("square_feet_range", [0, 0])):
        lines.append(f"- Square feet range: {econ.get('square_feet_range')}")
        lines.append(f"- Sales per square foot range: {econ.get('sales_per_square_foot_range')}")
    lines.append("")
    lines.append(f"All figures above are ranges/{Confidence.ASSUMPTION.value} unless directly sourced from evidence.")
    return "\n".join(lines)


def generate_spec(
    project_id: str,
    *,
    template: str = "general",
    include_citations: bool = True,
    include_unknowns: bool = True,
    non_infringing_mode: bool = True,
) -> dict[str, Any]:
    project = load_project(project_id)
    profile = read_json(normalized_dir(project_id) / "business_profile.json", {}) or {}
    sector = profile.get("sector") or detect_sector(project.business_type)
    menu = read_json(normalized_dir(project_id) / "menu_items.json", {}) or {}
    offer = read_json(analysis_dir(project_id) / "offer_map.json", {}) or {}
    offer_md = read_text(analysis_dir(project_id) / "offer_architecture.md")
    blueprint_md = read_text(analysis_dir(project_id) / "service_blueprint.md")
    econ = read_json(analysis_dir(project_id) / "unit_economics.json", {}) or {}
    competitor_md = read_text(analysis_dir(project_id) / "competitor_matrix.md")
    location_md = read_text(analysis_dir(project_id) / "location_model.md")
    operating_md = read_text(analysis_dir(project_id) / "operating_stack.md")
    coverage = calculate_coverage_score(project_id)
    summary = summarize_evidence(project_id)
    evidence_items = read_evidence(project_id)
    titles = _section_titles()

    def h(n: int) -> str:
        return f"## {n}. {titles.get(n, f'Section {n}')}"

    guardrail_items = _guardrail_lines()
    guardrails = (
        "\n".join(f"{i + 1}. {g}" for i, g in enumerate(guardrail_items))
        if non_infringing_mode and guardrail_items
        else "Non-infringement mode disabled."
    )

    field_checklist_lines = "\n".join(f"- {c}" for c in build_field_checklist(sector))
    sector_emphasis = _sector_emphasis_notes(sector)

    spec_lines = [
        f"# Business-to-Spec: {project.reference_business} -> Target in {project.target_location or 'TBD'}",
        "",
        h(1),
        f"- Reference appears to be a **{project.business_type}** (sector: {sector}) [{Confidence.STRONGLY_INFERRED.value}]",
        "- Recreate the operating model: offer architecture, service flow, staffing, and unit economics.",
        "- Do not copy branding, trade dress, or proprietary recipes.",
        f"- Evidence coverage: **{coverage['score_pct']}%** ({coverage['label']})",
    ]
    if sector_emphasis:
        spec_lines.append(f"- Sector emphasis ({_template_path(sector).name}): " + "; ".join(sector_emphasis))
    spec_lines += [
        "",
        h(2),
        f"- Name: {project.reference_business} [{Confidence.OBSERVED.value}]",
        f"- Reference location: {project.reference_location or 'unknown'}",
        f"- Service modes observed: {', '.join(profile.get('service_modes', [])) or 'unknown'}",
        f"- Customer occasions: {', '.join(profile.get('customer_occasions', []))}",
        f"- Opening hours: {profile.get('opening_hours') or 'not directly observed'} "
        f"[{profile.get('opening_hours_confidence', Confidence.UNKNOWN.value)}]",
        "",
        h(3),
        f"- Target location: {project.target_location or 'TBD'}",
        "- Adapt the model to local rent, labor, and customer mix while differentiating on throughput and consistency.",
        "- Position as an original concept inspired by observed patterns, not a clone.",
        "",
        h(4),
        *_business_model_canvas(sector, profile),
        "",
        h(5),
        offer_md or "_Run b2s_build_offer_map to populate._",
        "",
        h(6),
        _menu_or_catalog_section(sector, menu),
        "",
        h(7),
        "Discovery -> arrival -> order -> wait -> consume -> pay -> repeat"
        if sector != "local_service"
        else "Inquiry -> quote -> booking -> pre-service -> service delivery -> pay/close -> follow-up",
        "",
        h(8),
        blueprint_md or "_Run b2s_build_service_blueprint to populate._",
        "",
        h(9),
        location_md or "_Location model not yet generated._",
        "",
        h(10),
        operating_md or "_Operating stack not yet generated._",
        "",
        h(11),
        _staffing_section(sector, profile),
        "",
        h(12),
        _supplier_or_merchandising_section(sector),
        "",
        h(13),
        _unit_economics_narrative(sector, econ),
        "",
        h(14),
        competitor_md or "_Run b2s_build_competitor_matrix to populate._",
        "",
        h(15),
        f"- Location habit loops and review density are hard to copy quickly [{Confidence.WEAKLY_INFERRED.value}]",
        f"- Operational consistency and supplier relationships require time [{Confidence.ASSUMPTION.value}]",
        "",
        h(16),
        f"- {', '.join(offer.get('bottleneck_items', [])) or 'Queue/wait times, throughput'} [{Confidence.WEAKLY_INFERRED.value}]",
        f"- Rent and labor sensitivity; seasonality in the target market [{Confidence.ASSUMPTION.value}]",
        "",
        h(17),
        *[f"- {line}" for line in _opening_roadmap_lines()],
        "",
        h(18),
        field_checklist_lines,
        "",
        h(19),
        guardrails,
        "",
        h(20),
    ]

    if include_citations:
        spec_lines.append(f"- Evidence items: {summary['evidence_count']}")
        spec_lines.append(f"- Facts extracted: {summary['fact_count']}")
        spec_lines.append(f"- Coverage score: {coverage['score_pct']}% ({coverage['label']})")
        spec_lines.append("")
        spec_lines.append("### Source list")
        for item in evidence_items[:20]:
            spec_lines.append(f"- [{item.source_type}] {item.title or item.source_name or item.id}: {item.url} ({item.id})")

        registers = _fact_registers(evidence_items)
        for label in (
            Confidence.OBSERVED.value,
            Confidence.STRONGLY_INFERRED.value,
            Confidence.WEAKLY_INFERRED.value,
            Confidence.ASSUMPTION.value,
            Confidence.UNKNOWN.value,
        ):
            facts = registers.get(label, [])
            if not facts:
                continue
            spec_lines.append("")
            spec_lines.append(f"### {label.replace('_', ' ').title()} facts")
            for fact_line in facts[:25]:
                spec_lines.append(f"- {fact_line}")

    if include_unknowns:
        spec_lines.append("")
        spec_lines.append("### Unknowns register")
        for unknown in econ.get("unknowns", []) or [
            "Hidden BOH/back-office layout and exact equipment list",
            "Actual supplier contracts and prep/fulfillment processes",
            "Local permit requirements for target jurisdiction",
        ]:
            spec_lines.append(f"- {unknown} [{Confidence.UNKNOWN.value}]")
        for unknown in profile.get("known_unknowns", []):
            spec_lines.append(f"- {unknown} [{Confidence.UNKNOWN.value}]")

    spec_text = "\n".join(spec_lines)
    spec_path = outputs_dir(project_id) / "spec.md"
    write_text(spec_path, spec_text)

    opening_path = outputs_dir(project_id) / "opening_roadmap.md"
    roadmap_body = "\n".join(f"- {line}" for line in _opening_roadmap_lines())
    write_text(opening_path, f"# Opening Roadmap\n\n{roadmap_body}\n")

    return {
        "spec_path": str(spec_path),
        "opening_roadmap_path": str(opening_path),
        "sections": 20,
        "sector": sector,
        "coverage": coverage,
    }


# ---------------------------------------------------------------------------
# FDD-grade spec aggregation
# ---------------------------------------------------------------------------


def _coverage_and_summary(
    project_id: str,
    startup_costs: list[StartupCostLineItem],
    site_criteria: list[SiteCriteria],
    operating_stack: list[OperatingStackItem],
    sops: list[SOPItem],
    scenarios: list[UnitEconomicsScenario],
) -> tuple[float, dict[str, int], list[str]]:
    """Compute FDD-grade coverage and evidence summary across all sub-models.

    ``coverage_pct`` = share of fields whose EvidenceLabel is OBSERVED or
    INFERRED (i.e. not ASSUMPTION/LOCAL_REQUIRED/UNKNOWN). ``evidence_summary``
    is a count of items by EvidenceLabel. ``unknowns`` lists the LOCAL_REQUIRED
    and UNKNOWN items so downstream rendering can surface them.
    """
    labeled: list[str] = []
    for item in startup_costs:
        labeled.append(item.evidence_label)
    for item in site_criteria:
        labeled.append(item.evidence_label)
    for item in operating_stack:
        labeled.append(item.evidence_label)
    for item in sops:
        labeled.append(item.evidence_label)
    for item in scenarios:
        labeled.append(item.evidence_label)
    summary = {
        OBSERVED.value: 0,
        INFERRED_STRONG.value: 0,
        INFERRED_WEAK.value: 0,
        ASSUMPTION.value: 0,
        LOCAL_REQUIRED.value: 0,
        UNKNOWN.value: 0,
    }
    for lab in labeled:
        summary[lab] = summary.get(lab, 0) + 1

    known = summary[OBSERVED.value] + summary[INFERRED_STRONG.value] + summary[INFERRED_WEAK.value]
    total = len(labeled) or 1
    coverage_pct = round(100.0 * known / total, 1)

    unknowns: list[str] = []
    for c in startup_costs:
        if c.evidence_label in (LOCAL_REQUIRED.value, UNKNOWN.value):
            unknowns.append(f"Startup item '{c.description}' needs local quote/verification")
    for s in site_criteria:
        if s.evidence_label in (LOCAL_REQUIRED.value, UNKNOWN.value):
            unknowns.append(f"Site criterion '{s.name}' requires local validation")
    for o in operating_stack:
        if o.evidence_label in (LOCAL_REQUIRED.value, UNKNOWN.value):
            unknowns.append(f"Operating system '{o.name}' pricing needs local quote")
    return coverage_pct, summary, unknowns


def generate_fdd_grade_spec(
    project_id: str,
    *,
    business_type: str = "breakfast-cafe",
    target_location: str = "",
    include_guardrails: bool = True,
) -> FDDGradeSpec:
    """Aggregate every FDD-grade analyzer into a single FDDGradeSpec.

    Drives the seven upgraded analyzers (menu_engineering, unit_economics,
    operating_stack, location_model, service_blueprint, claim_validator, and
    the spec aggregation itself), collects their labeled sub-models, computes
    coverage/evidence summary, and persists both the structured FDDGradeSpec
    JSON and a 29-section markdown spec.
    """
    from .claim_validator import _build_fdd_guardrails
    from .location_model import build_location_model_fdd
    from .menu_engineering import to_fdd_menu_model
    from .operating_stack import build_operating_stack_fdd
    from .service_blueprint import build_service_blueprint_sops
    from .unit_economics import estimate_unit_economics_fdd

    project = load_project(project_id)
    sector = detect_sector(business_type)

    menu_model = to_fdd_menu_model(project_id)
    econ_fdd = estimate_unit_economics_fdd(project_id, business_type=business_type)
    startup_costs = econ_fdd["startup_costs"]
    scenarios = econ_fdd["scenarios"]
    operating_stack = build_operating_stack_fdd(project_id, business_type=business_type)
    site_criteria = build_location_model_fdd(
        project_id, target_location=target_location or project.target_location, business_type=business_type
    )
    sops = build_service_blueprint_sops(project_id, business_type=business_type)
    guardrails = _build_fdd_guardrails(project_id) if include_guardrails else {}

    coverage_pct, evidence_summary, unknowns = _coverage_and_summary(
        project_id, startup_costs, site_criteria, operating_stack, sops, scenarios
    )
    unknowns = list(unknowns) + list(menu_model.unknowns)

    spec = FDDGradeSpec(
        spec_id=f"fdd_{project_id}",
        project_id=project_id,
        reference_business=project.reference_business,
        business_type=business_type,
        generated_at=utc_now_iso(),
        startup_costs=startup_costs,
        site_criteria=site_criteria,
        operating_stack=operating_stack,
        sops=sops,
        unit_economics_scenarios=scenarios,
        coverage_pct=coverage_pct,
        unknowns=unknowns,
        evidence_summary=evidence_summary,
    )

    write_json(analysis_dir(project_id) / "fdd_grade_spec.json", spec.to_dict())
    _render_fdd_markdown(project_id, project, sector, spec, menu_model, guardrails, target_location)
    return spec


def _render_fdd_markdown(
    project_id: str,
    project: Any,
    sector: str,
    spec: FDDGradeSpec,
    menu_model: Any,
    guardrails: dict[str, Any],
    target_location: str,
) -> None:
    """Render the 29-section FDD-grade spec markdown from the template."""
    template_path = get_plugin_root() / "templates" / "fdd_grade_spec_template.md"
    template_text = read_text(template_path)
    coverage = calculate_coverage_score(project_id)
    target = target_location or project.target_location or "TBD"

    rendered = template_text.rstrip() + "\n"
    rendered = rendered.replace("{{business_name_or_concept}}", f"{project.reference_business} (recreated concept)")
    rendered = rendered.replace("{{reference_business}}", project.reference_business)
    rendered = rendered.replace("{{target_market}}", target)
    rendered = rendered.replace("{{coverage_pct}}", str(coverage["score_pct"]))
    rendered = rendered.replace("{{coverage_label}}", coverage["label"])

    body: list[str] = []
    body.append("### FDD site criteria")
    for c in spec.site_criteria:
        rng = f" ({c.min_value}-{c.max_value} {c.unit})" if c.unit else ""
        body.append(f"- {c.name}: {c.requirement}{rng} [weight {c.weight}, {c.evidence_label}]")
    body.append("### FDD equipment & build-out (from startup cost model)")
    for c in spec.startup_costs:
        if c.category in ("kitchen_equipment", "front_of_house", "build_out"):
            body.append(f"- {c.description}: {c.low_amount:,.0f}-{c.high_amount:,.0f} "
                        f"{c.currency} [{c.evidence_label}]")
    body.append("### FDD operating tech stack")
    for o in spec.operating_stack:
        body.append(f"- {o.name} (one-time {o.one_time_cost_range}, monthly {o.monthly_cost_range}) "
                    f"[{o.evidence_label}]")
    body.append("### FDD SOP bundle")
    for s in spec.sops:
        body.append(f"- {s.title}: {len(s.steps)} steps, {s.frequency}, owner {s.owner_role} "
                    f"[{s.evidence_label}]")
    body.append("### FDD startup cost model (LOW/BASE/HIGH)")
    for c in spec.startup_costs:
        base = round((c.low_amount + c.high_amount) / 2)
        body.append(f"- {c.description}: {c.low_amount:,.0f} / {base:,.0f} / {c.high_amount:,.0f} "
                    f"{c.currency} [{c.evidence_label}]")
    total_low = sum(c.low_amount for c in spec.startup_costs)
    total_high = sum(c.high_amount for c in spec.startup_costs)
    cur = spec.startup_costs[0].currency if spec.startup_costs else ""
    body.append(f"- **Total**: {total_low:,.0f} / {round((total_low + total_high) / 2):,.0f} / "
                f"{total_high:,.0f} {cur}")
    body.append("### FDD unit-economics scenarios")
    for s in spec.unit_economics_scenarios:
        body.append(f"- {s.scenario_type}: revenue {s.monthly_revenue_range}, "
                    f"fixed {s.monthly_fixed_cost_range}, break-even {s.break_even_units} "
                    f"[{s.evidence_label}]")
    body.append("### FDD legal & permit flags (LOCAL_REQUIRED)")
    for flag in (guardrails.get("hidden_fact_flags", []) if guardrails else []):
        body.append(f"- {flag['hazard']} - {flag['guidance']}")
    body.append("### FDD unknowns register")
    for u in spec.unknowns:
        body.append(f"- {u}")
    if guardrails:
        body.append("### FDD non-infringement guardrails")
        for g in guardrails.get("guardrails", []):
            body.append(f"- {g}")
        body.append(f"- Trademark flags: {len(guardrails.get('trademark_flags', []))}")
        body.append(f"- Copyright flags: {len(guardrails.get('copyright_flags', []))}")
        body.append(f"- Hidden-fact flags: {len(guardrails.get('hidden_fact_flags', []))}")
    body.append("### FDD evidence summary")
    body.append(f"- Coverage: {spec.coverage_pct}% of fields OBSERVED/INFERRED")
    body.append(f"- By label: {spec.evidence_summary}")

    rendered += "\n" + "\n".join(body) + "\n"
    write_text(outputs_dir(project_id) / "fdd_grade_spec.md", rendered)
