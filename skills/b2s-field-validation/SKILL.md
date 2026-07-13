---
name: b2s-field-validation
description: Turn unknowns and assumptions in a business-to-spec project into a concrete, sector-specific in-person field research plan (mystery-shop checklist, price capture, permit verification). Use after spec generation when evidence coverage is partial, validate_claims flags many unknowns, or the user asks how to verify/confirm the spec in person.
---

# B2S Field Validation

Desk research (websites, reviews, maps, adapters) can only get a spec so far — some
facts (actual queue behavior, real supplier pricing, permit specifics) require a human to
go verify them in the field. This skill turns the project's open `unknown`/`assumption`
items into an actionable checklist instead of leaving them as vague gaps.

## When to use

- After `b2s_validate_claims` reports a high `unknowns` count.
- Whenever evidence coverage (`summarize_evidence(project_id)["coverage"]["score_pct"]`)
  is below ~55% ("partial, many unknowns" per `config.COVERAGE_LABELS`).
- Before treating a `deep`-depth project as complete.

## Workflow

Run `/b2s field-plan <project_id>` or call `b2s_export_project` directly. This:

1. Rebuilds the assumption map (`build_assumption_map`) so riskiest/desirability/
   viability/feasibility assumptions are current.
2. Calls `analyzers.field_checklist.build_field_checklist(sector)`, which combines the
   sector-specific observation tasks below with a permit-verification line per
   `data/permit_checklist_seed.json` entry for that sector.
3. Writes `outputs/field_research_checklist.md`.

## Sector-specific checklist base (`SECTOR_FIELD_CHECKLIST`)

**cafe**: mystery-shop peak weekday-breakfast and weekend-brunch service; capture menu
prices/portion sizes on-site; observe queue, seating turns, and BOH throughput; visit 3
direct competitors in the trade area; collect supplier and equipment quotes.

**restaurant**: mystery-shop peak lunch and dinner service; capture menu prices, portion
sizes, and prime-cost inputs on-site; observe table-turn times and kitchen ticket times;
visit 3 direct competitors; check delivery-platform listings and commission rates.

**retail**: visit the store during peak and off-peak footfall windows; capture product
prices, SKU count, shelf/merchandising layout; observe checkout queue length and
conversion (browsers vs. buyers); visit 3 direct competitors; check supplier/wholesale
pricing and minimum order quantities.

**local_service**: request a live quote/booking as a mystery customer; capture pricing
tiers, service-area radius, and lead-time-to-booking; observe technician dispatch/travel
patterns if visiting in person; identify 3 direct competitors serving the same service
area; check insurance, licensing, and vehicle/equipment permit requirements.

## Permit verification

Each sector also gets a "Verify permit: `<item>` (with local authority)" line per
`permit_checklist_seed.json` (e.g. cafe: business registration, food service license,
health inspection readiness, fire safety certificate, signage permit). Permit
requirements are jurisdiction-specific and must never be presented as fact without
local verification — always keep them labeled `unknown` until confirmed.

## After field research

Feed findings back in as new evidence (`b2s_add_evidence` with `source_type=USER` or the
appropriate category, e.g. `MENU` for on-site price capture) and re-run the relevant
analyzer + `b2s_generate_spec` + `b2s_validate_claims` so the upgraded confidence labels
(from `assumption`/`unknown` to `observed`) flow through to the final spec.
