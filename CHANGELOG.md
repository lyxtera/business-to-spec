# Changelog

All notable changes to the business-to-spec plugin are documented here.

## [Unreleased] — FDD-Grade Upgrade (2026-07-14)

### Added
- **FDD-grade depth mode** (`fdd_grade`): full franchise-disclosure-grade physical-business
  operating spec with 29 required top-level sections + 10 appendices.
- **6-value evidence labeling** (`OBSERVED`, `INFERRED_STRONG`, `INFERRED_WEAK`,
  `ASSUMPTION`, `LOCAL_REQUIRED`, `UNKNOWN`) alongside the legacy `Confidence` enum.
- **`analyzers/fdd_grade.py`**: `assemble_fdd_grade_spec`, `gap_check_fdd_grade`,
  `generate_opening_playbook` — pure functions, side-effect free, never fabricate data
  (missing -> `UNKNOWN`, missing sub-models -> empty lists).
- **7 upgraded analyzers** for FDD-grade output: `spec_writer` (FDDGradeSpec, low/base/high
  startup + unit-economics scenarios), `claim_validator` (FDD mode, hidden-fact + verbatim
  reuse detection), `unit_economics` (cafe/restaurant formulas), `service_blueprint`,
  `operating_stack`, `location_model` (site criteria), `menu_engineering`.
- **New tools** (`tools.py` / `schemas.py`): `b2s_generate_fdd_grade_spec`,
  `b2s_build_fdd_models`, `b2s_estimate_unit_economics_fdd`, `b2s_build_fdd_guardrails`,
  `b2s_gap_check_fdd_grade`, `b2s_generate_opening_playbook`.
- **`skills/b2s-fdd-grade-spec/`** skill definition enumerating the 29 sections + 10
  appendices and evidence-label requirements.
- **Templates** (10): `fdd_grade_spec_template`, `fdd_grade_gap_check`, `startup_cost_model`,
  `opening_roadmap_gantt`, `operations_manual_outline`, `supplier_quote_matrix`,
  `staffing_schedule`, `field_research_work_order`, `financial_model_assumptions`,
  `local_permit_checklist`.
- **References** (8): `fdd_grade_spec_standard`, `physical_business_disclosure_sections`,
  `opening_obligations_reference`, `operations_manual_coverage`, `site_selection_criteria`,
  `startup_cost_taxonomy`, `cafe_equipment_reference`, `cafe_unit_economics_reference`,
  `evidence_labeling_policy`.
- **`data/fdd_grade_required_sections.json`**: machine-readable 29-section + 10-appendix
  checklist consumed by the gap checker.
- **Non-infringement guardrails**: trademark / copyright / hidden-fact hazard register;
  no brand, recipe, or trade-dress copying; product-of-independent-analysis clauses.

### Changed
- `config.VALID_DEPTHS` now includes `fdd_grade`.
- `models.py`: added FDD Pydantic models (`FDDGradeSpec`, `StartupCostLineItem`,
  `SiteCriteria`, `OperatingStackItem`, `SOPItem`, `UnitEconomicsScenario`, `OpeningPlaybook`,
  `OpeningPlaybookStep`) and the `EvidenceLabel` literal.
- `spec_writer.py`, `claim_validator.py`, `unit_economics.py`, `service_blueprint.py`,
  `operating_stack.py`, `location_model.py`, `menu_engineering.py`: extended for FDD-grade.
- Core skills updated to reference FDD-grade depth.

### Notes
- Tests are deferred to a later pass (backlog). The pipeline was manually validated: a sample
  breakfast-cafe spec generated 29/29 sections, 10/10 appendices, and passed the gap check.
- Financial figures are range-based or source/assumption-labeled; no single-point
  pseudo-precision; local permits/wages/rent/vendor quotes are marked `LOCAL_REQUIRED`.
