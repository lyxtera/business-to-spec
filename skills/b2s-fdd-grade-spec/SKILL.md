---
name: b2s-fdd-grade-spec
description: Produce a franchise-disclosure-grade (FDD-grade) operating spec for a recreated physical business — the 29 required sections + 10 appendices, every claim evidence-labeled (OBSERVED / INFERRED_STRONG / INFERRED_WEAK / ASSUMPTION / LOCAL_REQUIRED / UNKNOWN). Use when depth=fdd_grade, when the user asks for an "FDD-grade", "franchise-disclosure-grade", "operator-ready", or "29-section" spec, or mentions b2s-fdd-grade-spec.
---

# FDD-Grade Spec Skill

Turns a completed business-to-spec evidence bundle into an **operator-ready,
franchise-disclosure-grade** reconstruction spec: a faithful 29-section +
10-appendix operating document where every material claim is tagged with an
evidence label so a founder knows exactly how much weight to put on it.

This is the deepest mode (`depth=fdd_grade`). It is layered on top of the
standard/deep workflow — it assumes the offer map, service blueprint, unit
economics, operating stack, and location model already exist — and adds the
FDD-grade structure, the FDD-grade data models, and the strict gap check.

## When to load this skill

- The user explicitly requests `fdd_grade` depth (`/b2s spec "X" --type cafe --depth fdd_grade`).
- The user asks for an "FDD-grade", "franchise-disclosure-grade", "operator-ready", or "29-section" spec.
- Any time the deliverable must be defensible enough to hand to a builder, lender, or franchisee prospect.

## Core rules (in addition to the business-to-spec orchestrator rules)

1. **Every claim carries one evidence label.** No unlabeled financial figure,
   site fact, or operational claim. The six labels (from `models.EvidenceLabel`):
   - `OBSERVED` — directly seen on the reference (menu price, posted hours, signed lease). Highest weight.
   - `INFERRED_STRONG` — strongly implied by multiple independent public signals.
   - `INFERRED_WEAK` — plausible but weakly supported by a single signal.
   - `ASSUMPTION` — standard industry assumption plugged in where no evidence exists.
   - `LOCAL_REQUIRED` — unknowable without on-site fieldwork (permits, rent, wages, vendor quotes, exact lease terms).
   - `UNKNOWN` — no signal at all; left blank rather than guessed.
2. **Hidden facts are never stated as known.** Rent, wages, supplier contracts,
   true COGS, exact recipes, lease terms, private manuals, internal SOPs, and
   actual margins are labeled `ASSUMPTION`, `LOCAL_REQUIRED`, or `UNKNOWN`.
3. **No protected content copied.** Never paste brand names, trade dress, exact
   recipes, or proprietary manual language. Describe functionally.
4. **Startup cost model has low / base / high ranges** (or explains why unavailable).

## The 29 required top-level sections

These MUST all exist in the generated spec. Titles are matched by number prefix
+ normalized title substring (see `data/fdd_grade_required_sections.json`).

1. Executive operator summary
2. Evidence base and confidence map
3. Reference business deconstruction
4. Non-infringing adaptation strategy
5. Customer segments and use cases
6. Offer, menu, and service architecture
7. Pricing and purchase-trigger model
8. Site selection criteria
9. Layout, capacity, and throughput model
10. Equipment and build-out requirements
11. Supplier and procurement model
12. Inventory, prep, and waste model
13. Staffing model and labor schedule
14. Training plan
15. Operating technology stack
16. Customer journey and service blueprint (frontstage + backstage)
17. Backstage workflow blueprint
18. SOP bundle outline (opening, closing, prep, cleaning, inventory, ordering, training, incident, cash/POS closeout)
19. Startup cost model (low / base / high)
20. Monthly operating cost model
21. Revenue, unit economics, and break-even scenarios
22. Competitive landscape
23. Marketing and launch plan
24. Legal, permits, compliance, and local requirements
25. Opening roadmap (pre-lease → lease/design → permits → build-out → hiring → training → soft launch → launch → stabilization)
26. Risk register
27. Unknowns and field-validation checklist
28. Implementation work orders
29. Appendices (the 10 below)

## The 10 required appendices

A. Evidence index
B. Assumption register
C. Cost line item register
D. Vendor quote checklist
E. Staff role cards
F. Opening checklist
G. Closing checklist
H. Cleaning checklist
I. Inventory count checklist
J. Menu engineering table

## FDD-grade data models (from `models.py`)

Populate these dataclasses (each has `to_dict`/`from_dict` and carries an
`evidence_label` field typed to `EvidenceLabel`):

- `FDDGradeSpec` — top-level aggregate. Holds `startup_costs`, `site_criteria`,
  `operating_stack`, `sops`, `unit_economics_scenarios`, plus `coverage_pct`
  (share of fields OBSERVED/INFERRED) and `evidence_summary` (counts by label).
- `StartupCostLineItem` — one line of the startup-cost table. `low_amount` /
  `high_amount` ranges, `recurring` flag, `evidence_label`, `evidence_refs`.
- `SiteCriteria` — a site-selection criterion with optional `min_value` /
  `max_value` + `unit`, and a 0..1 `weight` for site scoring.
- `OperatingStackItem` — a POS/payments/payroll/etc. system with `one_time_cost_range`
  and `monthly_cost_range`.
- `SOPItem` — a standard operating procedure: ordered `steps`, `frequency`, `owner_role`.
- `UnitEconomicsScenario` — one of low / base / high projections with revenue,
  fixed/variable cost ranges, and `break_even_units`.

Bare module constants (`OBSERVED`, `INFERRED_STRONG`, `INFERRED_WEAK`,
`ASSUMPTION`, `LOCAL_REQUIRED`, `UNKNOWN`) are importable from `models` for
direct use in type hints and labels.

## Workflow

1. Confirm the project is at `depth=fdd_grade` (init with `--depth fdd_grade` or
   set it on the project). If the offer map / blueprint / economics / operating
   stack / location model are missing, run the **standard loop** first
   (`b2s_build_offer_map`, `b2s_build_service_blueprint`,
   `b2s_estimate_unit_economics`, `b2s_build_operating_stack`,
   `b2s_build_location_model`) — FDD-grade builds on those artifacts.
2. Build the FDD-grade models from collected evidence:
   - `StartupCostLineItem` rows → low/base/high ranges, every row `evidence_label`-ed.
   - `SiteCriteria` rows → scored site requirements.
   - `OperatingStackItem` rows → systems with cost ranges.
   - `SOPItem` rows → the 9 required SOP areas.
   - `UnitEconomicsScenario` rows → low / base / high scenarios.
   - Roll up into `FDDGradeSpec`, computing `coverage_pct` and `evidence_summary`.
3. Render the spec using `templates/fdd_grade_spec_template.md` (the 29-section
   scaffold) so every section and appendix is present, with the evidence label
   appended to each material claim.
4. Run `b2s_gap_check_fdd_grade` (strict mode). Every required section,
   appendix, SOP item, and roadmap phase must be present; every claim labeled;
   startup costs must have low/base/high; blueprint must have front + back.
   Fix any failures before marking the project `complete`.
5. Export via `b2s_export_project` (or the FDD-grade export pack).

## Machine-readable manifest

`data/fdd_grade_required_sections.json` is the authoritative checklist consumed
by the gap check — it lists `required_top_level_sections` (29),
`required_appendices` (10), `required_sop_items` (9), `required_roadmap_phases`
(9), and `validation_rules`. Keep this skill and that file in sync: if you add a
section here, add it there.

## Acceptance bar (from `references/fdd_grade_spec_standard.md`)

- All 29 top-level sections exist.
- All 10 appendices exist.
- Every financial number carries a source id, assumption note, or LOCAL_REQUIRED flag.
- The startup cost model has low/base/high ranges (or explains why unavailable).
- A non-infringement section and field-validation checklist are present.
- No instruction copies brand, trade dress, exact recipes, or proprietary manuals.

## Related skills

- `business-to-spec` — orchestrator entry point
- `b2s-cafe` / `b2s-restaurant` / `b2s-retail` / `b2s-local-service` — sector depth
- `b2s-field-validation` — turning unknowns into an in-person research plan
- `b2s-evidence-audit` — claim validation deep-dive
