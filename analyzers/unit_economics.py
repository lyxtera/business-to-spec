"""Unit economics estimation for physical businesses.

Each sector has a genuinely different revenue model, so build_* helpers below
produce distinct field sets:
  - cafe/restaurant: seat-based (seat_count, seat_turns, food/beverage cost %)
  - retail:          basket-based (basket_size, inventory_turns, gross_margin)
  - local_service:   job-based (jobs_per_week, service_area_radius, travel time)

All three still populate the shared square_feet_range / break_even fields so
downstream spec_writer.py can render a consistent econ section.
"""

from __future__ import annotations

from typing import Any

from ..models import Confidence, UnitEconomicsModel
from ..storage import analysis_dir, write_json, write_text
from .menu_engineering import load_menu_items
from .sector import detect_sector, sector_cost_defaults


def _range(value: float, spread: float = 0.15) -> list[float]:
    return [round(value * (1 - spread), 4), round(value * (1 + spread), 4)]


def _resolve_avg_ticket(
    prices: list[float], overrides: dict[str, Any], sector_defaults: dict[str, Any]
) -> list[float]:
    avg_ticket = overrides.get("average_ticket_range")
    if avg_ticket:
        return avg_ticket
    if prices:
        avg = sum(prices) / len(prices)
        return _range(avg, 0.25)
    return sector_defaults.get("average_ticket_range", [90000, 160000])


def _resolve_currency(currency: str, sector_defaults: dict[str, Any], menu_data: dict[str, Any]) -> str:
    resolved = currency or sector_defaults.get("currency", "IDR")
    items = menu_data.get("items", [])
    sample_currency = next((i.currency for i in items if i.currency != "unknown"), "")
    if sample_currency:
        resolved = sample_currency
    return resolved


def _square_feet_and_sales_density(
    overrides: dict[str, Any], sector_defaults: dict[str, Any], monthly_sales: float
) -> tuple[list[float], list[float]]:
    square_feet = (overrides or {}).get("square_feet_range") or sector_defaults.get(
        "square_feet_range", [800, 2000]
    )
    if monthly_sales and square_feet[0] and square_feet[1]:
        annual_sales = monthly_sales * 12
        density = [round(annual_sales / square_feet[1], 2), round(annual_sales / square_feet[0], 2)]
    else:
        density = [0.0, 0.0]
    return square_feet, density


def _build_seat_based_model(
    project_id: str,
    business_type: str,
    sector: str,
    sector_defaults: dict[str, Any],
    menu_data: dict[str, Any],
    prices: list[float],
    currency: str,
    overrides: dict[str, Any],
) -> UnitEconomicsModel:
    """cafe/restaurant: dine-in seat/order model with food + beverage COGS."""
    avg_ticket = _resolve_avg_ticket(prices, overrides, sector_defaults)
    daily_orders = overrides.get("daily_orders_range") or sector_defaults.get("daily_orders_range", [80, 220])
    food_cost = overrides.get("food_cost_pct_range") or sector_defaults.get("food_cost_pct_range", [0.28, 0.38])
    beverage_cost = overrides.get("beverage_cost_pct_range") or sector_defaults.get(
        "beverage_cost_pct_range", [0.15, 0.25]
    )
    labor_cost = overrides.get("labor_cost_pct_range") or sector_defaults.get("labor_cost_pct_range", [0.22, 0.35])
    seat_count = overrides.get("seat_count_range") or sector_defaults.get("seat_count_range", [25, 60])

    gross_margin = [
        round(1.0 - food_cost[1] * 0.6 - beverage_cost[1] * 0.4, 2),
        round(1.0 - food_cost[0] * 0.6 - beverage_cost[0] * 0.4, 2),
    ]
    gross_margin = [max(0.45, gross_margin[0]), min(0.80, gross_margin[1])]

    rent_monthly = overrides.get("rent_monthly_range") or sector_defaults.get("rent_monthly_range", [15000000, 45000000])
    other_fixed = overrides.get("other_fixed_monthly_range") or sector_defaults.get(
        "other_fixed_monthly_range", [5000000, 15000000]
    )

    mid_ticket = sum(avg_ticket) / 2
    mid_orders = sum(daily_orders) / 2
    daily_sales = mid_ticket * mid_orders
    monthly_sales = daily_sales * 30
    fixed_costs = sum(rent_monthly) / 2 + sum(other_fixed) / 2
    mid_margin = sum(gross_margin) / 2
    break_even_daily = fixed_costs / 30 / mid_margin if mid_margin > 0 else 0
    square_feet, sales_density = _square_feet_and_sales_density(overrides, sector_defaults, monthly_sales)

    return UnitEconomicsModel(
        currency=currency,
        average_ticket_range=avg_ticket,
        daily_orders_range=daily_orders,
        gross_margin_range=gross_margin,
        food_cost_pct_range=food_cost,
        beverage_cost_pct_range=beverage_cost,
        labor_cost_pct_range=labor_cost,
        rent_pct_range=[
            round(rent_monthly[0] / monthly_sales, 3) if monthly_sales else 0.08,
            round(rent_monthly[1] / monthly_sales, 3) if monthly_sales else 0.18,
        ],
        seat_count_range=seat_count,
        seat_turns_by_daypart=sector_defaults.get(
            "seat_turns_by_daypart",
            {"weekday_breakfast": [1.5, 3.0], "weekend_brunch": [2.5, 5.0]},
        ),
        break_even_daily_sales_range=[round(break_even_daily * 0.85, 2), round(break_even_daily * 1.15, 2)],
        square_feet_range=square_feet,
        sales_per_square_foot_range=sales_density,
        assumptions=[
            f"Average ticket inferred from menu prices or sector defaults [{Confidence.ASSUMPTION.value}]",
            f"Daily orders based on sector norms for {business_type} [{Confidence.ASSUMPTION.value}]",
            f"COGS and labor percentages are sector benchmark ranges [{Confidence.ASSUMPTION.value}]",
        ],
        unknowns=["Actual rent for target site", "Peak-hour labor hours", "Delivery platform mix and fees"],
    )


def _build_basket_based_model(
    project_id: str,
    business_type: str,
    sector: str,
    sector_defaults: dict[str, Any],
    menu_data: dict[str, Any],
    prices: list[float],
    currency: str,
    overrides: dict[str, Any],
) -> UnitEconomicsModel:
    """retail: transaction/basket model with markup-based gross margin and
    inventory turns instead of a food-cost %."""
    avg_ticket = _resolve_avg_ticket(prices, overrides, sector_defaults)
    daily_orders = overrides.get("daily_orders_range") or sector_defaults.get("daily_orders_range", [30, 150])
    labor_cost = overrides.get("labor_cost_pct_range") or sector_defaults.get("labor_cost_pct_range", [0.15, 0.25])
    basket_size = overrides.get("basket_size_range") or sector_defaults.get("basket_size_range", [1.5, 3.5])
    inventory_turns = overrides.get("inventory_turns_range") or sector_defaults.get(
        "inventory_turns_range", [4, 8]
    )

    items = menu_data.get("items", [])
    item_margins = [sum(i.estimated_contribution_margin_range) / 2 for i in items if i.price > 0]
    if item_margins:
        avg_margin = sum(item_margins) / len(item_margins)
        gross_margin = _range(avg_margin, 0.15)
    else:
        gross_margin = overrides.get("gross_margin_range") or sector_defaults.get(
            "gross_margin_range", [0.35, 0.55]
        )

    rent_monthly = overrides.get("rent_monthly_range") or sector_defaults.get("rent_monthly_range", [10000000, 40000000])
    other_fixed = overrides.get("other_fixed_monthly_range") or sector_defaults.get(
        "other_fixed_monthly_range", [3000000, 12000000]
    )

    mid_ticket = sum(avg_ticket) / 2
    mid_orders = sum(daily_orders) / 2
    daily_sales = mid_ticket * mid_orders
    monthly_sales = daily_sales * 30
    fixed_costs = sum(rent_monthly) / 2 + sum(other_fixed) / 2
    mid_margin = sum(gross_margin) / 2
    break_even_daily = fixed_costs / 30 / mid_margin if mid_margin > 0 else 0
    square_feet, sales_density = _square_feet_and_sales_density(overrides, sector_defaults, monthly_sales)

    return UnitEconomicsModel(
        currency=currency,
        average_ticket_range=avg_ticket,
        daily_orders_range=daily_orders,
        gross_margin_range=gross_margin,
        labor_cost_pct_range=labor_cost,
        rent_pct_range=[
            round(rent_monthly[0] / monthly_sales, 3) if monthly_sales else 0.08,
            round(rent_monthly[1] / monthly_sales, 3) if monthly_sales else 0.18,
        ],
        break_even_daily_sales_range=[round(break_even_daily * 0.85, 2), round(break_even_daily * 1.15, 2)],
        square_feet_range=square_feet,
        sales_per_square_foot_range=sales_density,
        basket_size_range=basket_size,
        inventory_turns_range=inventory_turns,
        assumptions=[
            f"Average ticket/basket inferred from product catalog or sector defaults [{Confidence.ASSUMPTION.value}]",
            f"Daily transactions based on sector norms for {business_type} [{Confidence.ASSUMPTION.value}]",
            f"Gross margin is a markup-based retail benchmark, not a food-cost % [{Confidence.ASSUMPTION.value}]",
        ],
        unknowns=["Actual rent for target site", "Peak footfall conversion rate", "Inventory shrink/markdown rate"],
    )


def _build_job_based_model(
    project_id: str,
    business_type: str,
    sector: str,
    sector_defaults: dict[str, Any],
    menu_data: dict[str, Any],
    prices: list[float],
    currency: str,
    overrides: dict[str, Any],
) -> UnitEconomicsModel:
    """local_service: job-based model (jobs/week, ticket size, service-area
    radius, dispatch/travel time) instead of seats or a food-cost %."""
    avg_ticket = _resolve_avg_ticket(prices, overrides, sector_defaults)
    jobs_per_week = overrides.get("jobs_per_week_range") or sector_defaults.get("jobs_per_week_range", [15, 60])
    labor_cost = overrides.get("labor_cost_pct_range") or sector_defaults.get("labor_cost_pct_range", [0.35, 0.55])
    gross_margin = overrides.get("gross_margin_range") or sector_defaults.get("gross_margin_range", [0.45, 0.65])
    service_area_radius = overrides.get("service_area_radius_km_range") or sector_defaults.get(
        "service_area_radius_km_range", [5, 20]
    )
    avg_travel_time = overrides.get("avg_travel_time_minutes_range") or sector_defaults.get(
        "avg_travel_time_minutes_range", [10, 35]
    )

    rent_monthly = overrides.get("rent_monthly_range") or sector_defaults.get("rent_monthly_range", [5000000, 20000000])
    other_fixed = overrides.get("other_fixed_monthly_range") or sector_defaults.get(
        "other_fixed_monthly_range", [2000000, 8000000]
    )

    mid_ticket = sum(avg_ticket) / 2
    mid_jobs_per_week = sum(jobs_per_week) / 2
    monthly_sales = mid_ticket * mid_jobs_per_week * (30 / 7)
    fixed_costs = sum(rent_monthly) / 2 + sum(other_fixed) / 2
    mid_margin = sum(gross_margin) / 2
    break_even_jobs_per_week = (fixed_costs * 7 / 30) / (mid_ticket * mid_margin) if mid_ticket and mid_margin else 0

    return UnitEconomicsModel(
        currency=currency,
        average_ticket_range=avg_ticket,
        gross_margin_range=gross_margin,
        labor_cost_pct_range=labor_cost,
        rent_pct_range=[
            round(rent_monthly[0] / monthly_sales, 3) if monthly_sales else 0.08,
            round(rent_monthly[1] / monthly_sales, 3) if monthly_sales else 0.18,
        ],
        jobs_per_week_range=jobs_per_week,
        service_area_radius_km_range=service_area_radius,
        avg_travel_time_minutes_range=avg_travel_time,
        # break_even_daily_sales_range is repurposed here to hold a
        # break-even *jobs per week* range so spec_writer/tests can still
        # rely on a single "break even" field name across sectors.
        break_even_daily_sales_range=[
            round(break_even_jobs_per_week * 0.85, 2),
            round(break_even_jobs_per_week * 1.15, 2),
        ],
        assumptions=[
            f"Ticket size inferred from stated pricing or sector defaults [{Confidence.ASSUMPTION.value}]",
            f"Jobs/week based on sector norms for {business_type} [{Confidence.ASSUMPTION.value}]",
            f"Break-even figure is jobs/week, not daily sales, for this sector [{Confidence.ASSUMPTION.value}]",
        ],
        unknowns=["Actual service-area drive times", "No-show/cancellation rate", "Materials cost variability by job type"],
    )


def estimate_unit_economics(
    project_id: str,
    *,
    business_type: str = "breakfast-cafe",
    currency: str = "",
    overrides: dict[str, Any] | None = None,
) -> UnitEconomicsModel:
    sector = detect_sector(business_type)
    sector_defaults = sector_cost_defaults(sector)
    menu_data = load_menu_items(project_id)
    prices = [i.price for i in menu_data.get("items", []) if i.price > 0]
    overrides = overrides or {}
    resolved_currency = _resolve_currency(currency, sector_defaults, menu_data)

    builders = {
        "retail": _build_basket_based_model,
        "local_service": _build_job_based_model,
    }
    builder = builders.get(sector, _build_seat_based_model)
    model = builder(
        project_id, business_type, sector, sector_defaults, menu_data, prices, resolved_currency, overrides
    )

    write_json(analysis_dir(project_id) / "unit_economics.json", model.to_dict())
    md = ["# Unit Economics", "", f"Sector: {sector}", f"Currency: {model.currency}"]
    md.append(f"Average ticket range: {model.average_ticket_range}")
    if sector == "local_service":
        md.append(f"Jobs per week range: {model.jobs_per_week_range}")
        md.append(f"Service-area radius (km): {model.service_area_radius_km_range}")
        md.append(f"Avg travel time (min): {model.avg_travel_time_minutes_range}")
        md.append(f"Break-even jobs/week range: {model.break_even_daily_sales_range}")
    else:
        md.append(f"Daily orders range: {model.daily_orders_range}")
        md.append(f"Break-even daily sales range: {model.break_even_daily_sales_range}")
        if sector == "retail":
            md.append(f"Basket size range: {model.basket_size_range}")
            md.append(f"Inventory turns range: {model.inventory_turns_range}")
        else:
            md.append(f"Food cost % range: {model.food_cost_pct_range}")
            md.append(f"Beverage cost % range: {model.beverage_cost_pct_range}")
            md.append(f"Seat count range: {model.seat_count_range}")
    md.append(f"Gross margin range: {model.gross_margin_range}")
    md.append(f"Labor cost % range: {model.labor_cost_pct_range}")
    md.append(f"Square feet range: {model.square_feet_range}")
    md.append(f"Sales per square foot range: {model.sales_per_square_foot_range}")
    md.append("")
    md.append("## Assumptions")
    for assumption in model.assumptions:
        md.append(f"- {assumption}")
    md.append("")
    md.append("## Unknowns")
    for unknown in model.unknowns:
        md.append(f"- {unknown} [{Confidence.UNKNOWN.value}]")
    write_text(analysis_dir(project_id) / "unit_economics.md", "\n".join(md))
    return model
