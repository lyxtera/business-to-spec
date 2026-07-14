"""Business-to-spec Hermes plugin registration."""

from __future__ import annotations

from pathlib import Path

from . import schemas, tools


def register(ctx):
    """Wire schemas to handlers and register hooks, commands, and skills."""
    tools._dispatch_tool = ctx.dispatch_tool

    # Register bundled skills from skills/ (each dir contains a SKILL.md).
    # Registered as business_to_spec:<name> so they are addressable via skill_view().
    skills_dir = Path(__file__).resolve().parent / "skills"
    if skills_dir.is_dir():
        for child in sorted(skills_dir.iterdir()):
            skill_md = child / "SKILL.md"
            if child.is_dir() and skill_md.exists():
                ctx.register_skill(child.name, skill_md)

    tool_defs = [
        ("b2s_init_project", schemas.B2S_INIT_PROJECT, tools.init_project),
        ("b2s_add_evidence", schemas.B2S_ADD_EVIDENCE, tools.add_evidence),
        ("b2s_import_web_snapshot", schemas.B2S_IMPORT_WEB_SNAPSHOT, tools.import_web_snapshot),
        ("b2s_extract_menu", schemas.B2S_EXTRACT_MENU, tools.extract_menu),
        ("b2s_mine_reviews", schemas.B2S_MINE_REVIEWS, tools.mine_reviews),
        ("b2s_build_competitor_matrix", schemas.B2S_BUILD_COMPETITOR_MATRIX, tools.build_competitor_matrix),
        ("b2s_build_offer_map", schemas.B2S_BUILD_OFFER_MAP, tools.build_offer_map),
        ("b2s_build_service_blueprint", schemas.B2S_BUILD_SERVICE_BLUEPRINT, tools.build_service_blueprint),
        ("b2s_estimate_unit_economics", schemas.B2S_ESTIMATE_UNIT_ECONOMICS, tools.estimate_unit_economics),
        ("b2s_generate_spec", schemas.B2S_GENERATE_SPEC, tools.generate_spec),
        ("b2s_validate_claims", schemas.B2S_VALIDATE_CLAIMS, tools.validate_claims),
        ("b2s_export_project", schemas.B2S_EXPORT_PROJECT, tools.export_project),
        ("b2s_generate_fdd_grade_spec", schemas.B2S_GENERATE_FDD_GRADE_SPEC, tools.generate_fdd_grade_spec),
        ("b2s_gap_check_fdd_grade", schemas.B2S_GAP_CHECK_FDD_GRADE, tools.gap_check_fdd_grade),
        ("b2s_generate_opening_playbook", schemas.B2S_GENERATE_OPENING_PLAYBOOK, tools.generate_opening_playbook),
        ("b2s_build_fdd_models", schemas.B2S_BUILD_FDD_MODELS, tools.build_fdd_models),
        ("b2s_estimate_unit_economics_fdd", schemas.B2S_ESTIMATE_UNIT_ECONOMICS_FDD, tools.estimate_unit_economics_fdd),
        ("b2s_build_fdd_guardrails", schemas.B2S_BUILD_FDD_GUARDRAILS, tools.build_fdd_guardrails),
    ]

    for name, schema, handler in tool_defs:
        ctx.register_tool(
            name=name,
            toolset="business_to_spec",
            schema=schema,
            handler=handler,
        )

    ctx.register_hook("pre_llm_call", tools.inject_active_project_context)
    ctx.register_hook("post_tool_call", tools.audit_tool_call)

    ctx.register_command(
        "b2s",
        tools.handle_b2s_command,
        description="Business-to-spec project commands",
        args_hint="start|quick|spec|collect|audit|refresh|field-plan|help",
    )
    ctx.register_command(
        "business-to-spec",
        tools.handle_b2s_command,
        description="Alias for /b2s",
        args_hint="start|quick|spec|collect|audit|refresh|field-plan|help",
    )


