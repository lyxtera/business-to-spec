---
name: b2s-retail
description: Retail storefront sector depth pack for business-to-spec covering product-catalog extraction, basket roles, markup-based margin, and basket/inventory-turn unit economics. Use after business-to-spec detects sector=retail.
---

# B2S Retail Sector Pack

Applies when `analyzers.sector.detect_sector(business_type)` resolves to `"retail"`
(aliases: `retail`, `storefront`, `boutique`, `shop`, `store`).

## Why retail is different from cafe/restaurant

Retail storefronts don't have a "menu" — `b2s_extract_menu` automatically routes retail
projects to `analyzers.retail_catalog.extract_product_catalog` instead of the food-menu
parser. It reuses the same line/price parsing engine but produces a **product-category
architecture** with **basket roles** and **markup-based margin** instead of food-cost %.

## Product categories

`RETAIL_CATEGORY_KEYWORDS` auto-detects: `apparel`, `footwear`, `accessories`, `beauty`,
`home_goods`, `food_and_beverage_retail`, `electronics`, `gifts_and_stationery`, falling
back to the category header text or `general_merchandise` if no keyword matches.

## Basket roles

Each extracted item gets an `infer_basket_role` label with an associated margin range
(`BASKET_ROLE_MARGIN`):

| Role | Meaning | Margin range |
|---|---|---|
| `anchor` | First/flagship item in the list — draws the customer in | 0.35–0.50 |
| `margin_driver` | Apparel/footwear/home_goods/beauty items — carries most profit | 0.55–0.75 |
| `impulse_addon` | Low-price food/beverage/gift items near checkout | 0.45–0.65 |
| `traffic_driver` | Everything else — brings people in, thinner margin | 0.20–0.40 |

`estimated_basket_size_range` (items per transaction) is **always** an `assumption`
(default `[2, 4]`) — it can't be derived from a product list alone and must be flagged
for field validation, not presented as fact.

## Tool sequence

1. `b2s_extract_menu(project_id, text=..., business_type="retail")` — produces categories, price bands per category, `hero_items` (anchors), `addon_signals` (impulse add-ons)
2. `b2s_build_competitor_matrix(project_id, competitors=[...])`
3. `b2s_build_offer_map(project_id)`
4. `b2s_build_service_blueprint(project_id, business_type="retail")` — stage set: discovery → arrival → order (browse/select) → pay_or_close → repeat. Failure points: `checkout_wait_time`, `stockouts`, `fitting_room_bottleneck`
5. `b2s_estimate_unit_economics(project_id, business_type="retail")` — basket-based model (see below)

## Unit economics fields (basket-based model)

Instead of food-cost %, retail unit economics uses: `gross_margin_range` (override
food/beverage cost % directly), `basket_size_range` (items per transaction),
`inventory_turns_range` (annual), `square_feet_range`, `sales_per_square_foot_range`,
`rent_monthly_range`, `other_fixed_monthly_range`, `break_even_daily_sales_range`.
Pass any as a `[low, high]` override to `b2s_estimate_unit_economics` once real numbers
are collected.

## Human-in-the-loop notes specific to retail

- Basket size, footfall, and conversion rate are almost never public — ask the user to
  visit during peak/off-peak windows and count browsers vs. buyers (see
  `b2s-field-validation`'s mystery-shop checklist).
- Wholesale/supplier pricing (needed to sanity-check markup assumptions) requires a
  direct trade inquiry — ask: "Can you check supplier/wholesale pricing and minimum
  order quantities for a comparable product line?"

Use template `retail` when calling `b2s_generate_spec` (auto-selected by default).
