---
name: b2s-cafe
description: Cafe and coffee-shop sector depth pack for business-to-spec — dayparts, Kasavana menu-engineering matrix, service blueprint, seat-based unit economics. Use after business-to-spec detects sector=cafe (business_type contains cafe/coffee-shop/breakfast-cafe).
---

# B2S Cafe Sector Pack

Applies when `analyzers.sector.detect_sector(business_type)` resolves to `"cafe"`
(aliases: `breakfast-cafe`, `coffee-shop`, `cafe`, `coffee shop`).

## What to analyze

- **Dayparts** (`sector_daypart_hints("cafe")`): weekday breakfast, weekend brunch, remote-work, grab-and-go
- **Offer**: espresso/filter coffee, breakfast mains, toast, pastry, sides, retail coffee beans
- **Equipment** (`equipment_taxonomy.json`): front-of-house — POS terminal, display case, seating zone, queue signage; back-of-house — espresso machine, grinders, batch brewer, refrigeration, hot line, dishwasher
- **Staffing roles**: barista, line cook, cashier/server, prep cook, shift lead, manager
- **Bottlenecks**: espresso station throughput, hot-line ticket times, cashier queue, seating capacity, dishwashing, delivery-platform disruption

## Tool sequence

1. `b2s_extract_menu(project_id, text=..., business_type="breakfast-cafe")` — parses items into categories/price bands; confidence is `strongly_inferred` for regex-parsed prices (never `observed` unless a human explicitly confirmed the price on-site)
2. `b2s_mine_reviews(project_id, reviews=[...])` — mines queue/seating/coffee-quality themes; also populates `MenuItem.review_mentions` so the Kasavana matrix (below) has a popularity signal
3. `b2s_build_offer_map(project_id)` — assigns item roles (see below) and pulls in `review_bottlenecks` from mined reviews
4. `b2s_build_service_blueprint(project_id, business_type=...)` — cafe stage set: discovery → arrival → queue_or_seating → order → await → consume → pay_or_close → repeat
5. `b2s_estimate_unit_economics(project_id, business_type=...)` — seat-based model (see below)

## Kasavana menu-engineering matrix

`b2s_mine_reviews` automatically calls `classify_kasavana_matrix` on the current menu once
review data exists. Each `MenuItem.kasavana_quadrant` becomes one of:

- **star** — high review popularity + high margin: protect and promote
- **plowhorse** — high popularity + low margin: reprice or cut ingredient cost
- **puzzle** — low popularity + high margin: needs better positioning/marketing
- **dog** — low popularity + low margin: candidate to redesign or remove
- **unclassified** — no review-mention signal yet; classification requires `b2s_mine_reviews` to have run first. Never guess a quadrant without this signal — report it as `unknown`.

## Item roles (offer map)

- `core` — breakfast mains, popular brunch dishes
- `differentiator` — signature dish, specialty drink, ambience-driven item
- `margin_engine` — coffee, pastry, sides (typically highest contribution margin)
- `traffic_driver` — photogenic brunch item, breakfast combo
- `bottleneck` — espresso drinks, eggs, pancakes, seating (high demand, constrained throughput)

## Unit economics fields (seat-based model)

`b2s_estimate_unit_economics` builds a seat-based model for cafes: `average_ticket_range`,
`daily_orders_range`, `seat_count_range`, `square_feet_range`, `food_cost_pct_range`,
`beverage_cost_pct_range`, `labor_cost_pct_range`, `rent_monthly_range`,
`other_fixed_monthly_range`, `break_even_daily_sales_range`. Pass any as an override
(2-element `[low, high]` array) once real numbers are collected in the field; otherwise
sector defaults from `data/default_cost_ranges.json` are used and labeled `assumption`.

## Human-in-the-loop notes specific to cafes

- Seat count and queue behavior are rarely stated online — ask the user to describe photos
  ("Can you describe photos of the venue: seating count, counter/queue layout, equipment
  visible, ambience?") or do a mystery-shop visit (see `b2s-field-validation`).
- Menu prices drift often; re-confirm via `/b2s refresh` if the project is more than a
  few weeks old (see `b2s-refresh-monitor`).

Use template `cafe` when calling `b2s_generate_spec` (auto-selected by default).
