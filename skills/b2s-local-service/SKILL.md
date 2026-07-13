---
name: b2s-local-service
description: Local service business sector depth pack for business-to-spec covering booking funnels, dispatch/service-area constraints, and job-based unit economics. Use after business-to-spec detects sector=local_service (cleaning, repair, wellness, fitness, home services, and other appointment/dispatch-driven businesses).
---

# B2S Local Service Sector Pack

Applies when `analyzers.sector.detect_sector(business_type)` resolves to `"local_service"`
(aliases: `local-service`, `service-business`, `wellness`, `fitness`, `service`, `services`
— matched on word boundaries, so "self-service cafe" and "full-service restaurant"
correctly resolve to `cafe`/`restaurant` instead, not `local_service`).

## Must include in the spec

- Service packages and pricing tiers (fixed price, hourly, or quote-based)
- Booking funnel and labor/technician capacity
- Service-area radius and dispatch constraints
- Review/referral loop and local-SEO dependency (most local-service demand is
  maps/review-driven, not walk-in)
- Repeat-service economics (contract/subscription vs. one-off jobs)

## Service blueprint (job stage set)

`b2s_build_service_blueprint(project_id, business_type=...)` uses a 7-stage local-service
flow distinct from cafe/restaurant/retail:

`inquiry → quote → booking → pre_service → service_delivery → pay_or_close → follow_up`

Key backstage details per stage: `quote` involves scoping and travel-time estimation;
`booking` involves dispatch scheduling and technician/route assignment; `service_delivery`
is technician execution against a checklist/SOP. Failure points surfaced automatically:
`booking_lead_time`, `technician_availability`, `travel_time_between_jobs`.

## Tool sequence

1. `b2s_mine_reviews(project_id, reviews=[...])` — mines response-time, punctuality, and quality-of-work themes (menu extraction is not applicable to most local-service businesses; skip `b2s_extract_menu` unless the business sells packaged products alongside services)
2. `b2s_build_competitor_matrix(project_id, competitors=[...])`
3. `b2s_build_offer_map(project_id)` — cross-references `service_model_taxonomy.json` (`appointment`, `dispatch`, `walk_in`) with observed service modes
4. `b2s_build_service_blueprint(project_id, business_type="local-service")`
5. `b2s_estimate_unit_economics(project_id, business_type="local-service")` — job-based model (see below)

## Unit economics fields (job-based model)

Instead of seat/basket metrics: `jobs_per_week_range`, `service_area_radius_km_range`,
`avg_travel_time_minutes_range`, `average_ticket_range` (per-job price),
`gross_margin_range`, `labor_cost_pct_range`, `rent_monthly_range` (if a physical base
exists), `other_fixed_monthly_range`, `break_even_daily_sales_range`. Pass any as a
`[low, high]` override once real numbers are collected.

## Staffing and equipment

`equipment_taxonomy.json` for `local_service`: front-of-house — booking page, reception,
service bay; back-of-house — dispatch system, tool storage, vehicle/equipment. Staffing
roles: technician, dispatcher, customer support, owner-operator.

## Human-in-the-loop notes specific to local service

- Pricing is frequently quote-based and not listed publicly — ask the user: "Can you
  request a live quote/booking as a mystery customer and report the price, scope, and
  lead time offered?" This is also the first item in `b2s-field-validation`'s checklist.
- Insurance, professional licensing, and vehicle/equipment permits vary heavily by
  jurisdiction — always mark these `unknown` until verified with the local authority
  (see `permit_checklist_seed.json` → `local_service`).

Use template `local_service` when calling `b2s_generate_spec` (auto-selected by default).
