---
name: b2s-restaurant
description: Restaurant sector depth pack for business-to-spec covering QSR, fast-casual, casual, fine-dining, bakery, and bar sub-types, prime-cost economics, and dine-in/delivery service blueprint. Use after business-to-spec detects sector=restaurant.
---

# B2S Restaurant Sector Pack

Applies when `analyzers.sector.detect_sector(business_type)` resolves to `"restaurant"`
(aliases: `restaurant`, `qsr`, `fast-casual`, `bakery`, `bar`).

## Restaurant type detection

`analyzers.business_profile.detect_restaurant_type(evidence_items)` scans evidence
raw text for keyword signals, checked in this priority order (most specific first):

| Type | Keyword signals |
|---|---|
| `fine_dining` | fine dining, tasting menu, chef's table, michelin, degustation |
| `bakery` | bakery, patisserie, boulangerie |
| `bar` | bar, pub, gastropub, taproom, brewery, cocktail |
| `qsr` | fast food, drive-thru, drive-through, counter service, qsr |
| `fast_casual` | fast casual, build your own, order at counter |
| `delivery_heavy` | delivery only, cloud kitchen, ghost kitchen, dark kitchen |
| `casual` | casual dining, family restaurant, bistro, diner (also the default when no keyword matches, labeled `unknown` confidence) |

This runs automatically inside `b2s_generate_spec` (via `build_business_profile`) — you
don't need to call it directly. If a restaurant's type is ambiguous from public evidence,
it defaults to `casual` with `unknown` confidence; don't state a sub-type as fact unless a
keyword signal or the user explicitly confirmed it.

## Must include in the spec

- Menu engineering and category architecture (same Kasavana matrix as `b2s-cafe` — see that skill for quadrant definitions)
- Reservation/walk-in/order flow appropriate to the detected sub-type (QSR has no reservation stage; fine dining does)
- Kitchen line and dining-room model, including ticket times
- Delivery/takeout economics and commission-rate exposure if the reference business lists on delivery platforms
- Prime cost model: `food_cost_pct_range` + `beverage_cost_pct_range` + `labor_cost_pct_range` combined

## Tool sequence

1. `b2s_extract_menu(project_id, text=..., business_type="restaurant")`
2. `b2s_mine_reviews(project_id, reviews=[...])` — mines table-turn/wait-time/dish-quality themes
3. `b2s_build_competitor_matrix(project_id, competitors=[...])` — direct-competitor classification uses category/offer-summary term matching (not price level alone), so pass a `menu_or_offer_summary` or `notes` field per competitor for accurate direct-vs-indirect classification
4. `b2s_build_offer_map(project_id)`
5. `b2s_build_service_blueprint(project_id, business_type="restaurant")` — stage set: discovery → arrival → order → await → consume → pay_or_close → repeat (no queue_or_seating stage; reservation handling is embedded in `arrival`)
6. `b2s_estimate_unit_economics(project_id, business_type="restaurant")` — same seat-based model fields as cafe (`average_ticket_range`, `seat_count_range`, `square_feet_range`, prime-cost ranges, `break_even_daily_sales_range`)

## Failure points to flag

`kitchen_ticket_times`, `table_turn_rate`, `delivery_order_disruption` — surfaced
automatically in `b2s_build_service_blueprint`'s `failure_points`.

## Human-in-the-loop notes specific to restaurants

- Delivery-platform commission rates and menu markups are almost never public — ask the
  user: "Can you check the reference business's listing on delivery platforms (commission
  rate, menu price vs. in-store price, ratings) and paste what you find?"
- Reservation availability patterns (fully booked windows) are a strong signal for peak
  dayparts — ask the user to check the reservation widget at different times if scraping
  fails.

Use template `restaurant` when calling `b2s_generate_spec` (auto-selected by default).
