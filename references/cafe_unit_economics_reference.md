# Cafe Unit Economics Reference

Generic unit-economics formulas and ranges for a cafe / breakfast-cafe / coffee concept.
The plugin's `unit_economics` analyzer implements these; all outputs are ranges, never
single-point pseudo-precision.

## Core formulas

```
average_ticket      = revenue / transactions
food_cost_pct       = food_cogs / food_sales
beverage_cost_pct   = beverage_cogs / beverage_sales
prime_cost_pct      = (cogs + labor) / revenue
occupancy_cost_pct  = (rent + utilities + insurance) / revenue
contribution_margin = revenue - (cogs + labor + occupancy + other_variable)
break_even_revenue  = fixed_costs / contribution_margin_pct
break_even_covers   = break_even_revenue / average_ticket
orders_per_labor_hr = transactions / labor_hours
revenue_per_sqft    = annual_revenue / square_feet
seat_turns          = covers / seats
peak_hour_capacity  = min(order_intake, production_capacity, payment_capacity, seating)
```

## Typical ranges (ASSUMPTION — confirm locally)

| Metric | Low | Base | High |
|---|---|---|---|
| Food/beverage COGS % | 26% | 32% | 40% |
| Labor % of revenue | 22% | 28% | 35% |
| Occupancy % of revenue | 10% | 15% | 22% |
| Prime cost % | 58% | 70% | 82% |
| Average ticket (IDR, Bali cafe) | 60,000 | 95,000 | 150,000 |
| Daily covers | 60 | 110 | 200 |
| Seat turns (lunch) | 1.5 | 2.5 | 4.0 |

## Scenario outputs

The analyzer must always emit: conservative, base, optimistic, break_even.

## Non-infringement

No figure here is tied to a specific business's confidential financials. All are generic
planning ranges; the plugin replaces them with evidence-derived ranges where available and
labels everything ASSUMPTION / LOCAL_REQUIRED otherwise.
