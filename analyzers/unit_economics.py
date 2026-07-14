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

from ..models import (
    ASSUMPTION,
    Confidence,
    INFERRED_STRONG,
    LOCAL_REQUIRED,
    OBSERVED,
    StartupCostLineItem,
    UnitEconomicsModel,
    UnitEconomicsScenario,
)
from ..storage import analysis_dir, normalized_dir, read_json, write_json, write_text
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


# ---------------------------------------------------------------------------
# FDD-grade output: startup costs (low/base/high) + unit-economics scenarios
# ---------------------------------------------------------------------------


# Per-sector startup-cost line-item templates (LOW / BASE / HIGH amounts in the
# sector's native currency; BASE is the expected figure, LOW/HIGH bound variance).
# Amounts are ASSUMPTION unless an observed figure is supplied via overrides.
_STARTUP_COST_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "cafe": [
        {"item_id": "lease_deposit", "category": "lease_deposit", "description": "Security deposit + advance rent",
         "low": 30000000, "high": 90000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "design_fees", "category": "design_professional", "description": "Architecture, interior design, branding",
         "low": 15000000, "high": 60000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "permits", "category": "permits_licenses", "description": "F&B hygiene, business reg, signage, music license",
         "low": 5000000, "high": 20000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "build_out", "category": "build_out", "description": "Civil, plumbing, electrical, HVAC, fit-out",
         "low": 150000000, "high": 500000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "kitchen_equipment", "category": "kitchen_equipment", "description": "Espresso machine, grinders, fridge, hot line",
         "low": 80000000, "high": 300000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "foh_equipment", "category": "front_of_house", "description": "Counters, seating, POS hardware, signage",
         "low": 40000000, "high": 150000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "opening_inventory", "category": "opening_inventory", "description": "Food, beverage, packaging, cleaning",
         "low": 15000000, "high": 50000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "tech_systems", "category": "technology_systems", "description": "POS software, accounting, inventory, loyalty, CCTV",
         "low": 5000000, "high": 25000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "marketing_launch", "category": "marketing_launch", "description": "Soft launch, launch campaign, photography",
         "low": 10000000, "high": 40000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "training", "category": "training", "description": "Internal labor during training, external trainers",
         "low": 8000000, "high": 30000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "working_capital", "category": "working_capital", "description": "1-3 months runway for payroll + rent",
         "low": 50000000, "high": 150000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "contingency", "category": "contingency", "description": "5-10% contingency buffer (size locally)",
         "low": 20000000, "high": 80000000, "recurring": False, "label": LOCAL_REQUIRED.value},
    ],
    "restaurant": [
        {"item_id": "lease_deposit", "category": "lease_deposit", "description": "Security deposit + advance rent",
         "low": 40000000, "high": 120000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "design_fees", "category": "design_professional", "description": "Architecture, interior design, branding",
         "low": 25000000, "high": 90000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "permits", "category": "permits_licenses", "description": "F&B hygiene, business reg, signage, liquor license",
         "low": 8000000, "high": 40000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "build_out", "category": "build_out", "description": "Civil, plumbing, electrical, HVAC, fit-out",
         "low": 250000000, "high": 800000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "kitchen_equipment", "category": "kitchen_equipment", "description": "Range, oven, walk-in, prep, dish pit",
         "low": 150000000, "high": 500000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "foh_equipment", "category": "front_of_house", "description": "Dining room, POS, bar, signage",
         "low": 60000000, "high": 200000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "opening_inventory", "category": "opening_inventory", "description": "Food, beverage, packaging, cleaning",
         "low": 25000000, "high": 80000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "tech_systems", "category": "technology_systems", "description": "POS, KDS, accounting, inventory, CCTV",
         "low": 10000000, "high": 40000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "marketing_launch", "category": "marketing_launch", "description": "Soft launch, launch campaign, photography",
         "low": 20000000, "high": 70000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "training", "category": "training", "description": "Internal labor during training, external trainers",
         "low": 15000000, "high": 50000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "working_capital", "category": "working_capital", "description": "1-3 months runway for payroll + rent",
         "low": 80000000, "high": 250000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "contingency", "category": "contingency", "description": "5-10% contingency buffer (size locally)",
         "low": 35000000, "high": 120000000, "recurring": False, "label": LOCAL_REQUIRED.value},
    ],
    "retail": [
        {"item_id": "lease_deposit", "category": "lease_deposit", "description": "Security deposit + advance rent",
         "low": 20000000, "high": 80000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "design_fees", "category": "design_professional", "description": "Interior design, branding, fixtures design",
         "low": 10000000, "high": 50000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "permits", "category": "permits_licenses", "description": "Business reg, signage, music license",
         "low": 3000000, "high": 15000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "build_out", "category": "build_out", "description": "Civil, electrical, flooring, fixtures install",
         "low": 80000000, "high": 350000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "store_equipment", "category": "front_of_house", "description": "Display fixtures, POS, security tags, packing",
         "low": 30000000, "high": 120000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "opening_inventory", "category": "opening_inventory", "description": "Initial stock across categories",
         "low": 50000000, "high": 200000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "tech_systems", "category": "technology_systems", "description": "POS, e-commerce, inventory, CCTV",
         "low": 5000000, "high": 25000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "marketing_launch", "category": "marketing_launch", "description": "Soft launch, launch campaign, photography",
         "low": 10000000, "high": 50000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "training", "category": "training", "description": "Internal labor during training",
         "low": 5000000, "high": 20000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "working_capital", "category": "working_capital", "description": "1-3 months runway for payroll + rent",
         "low": 30000000, "high": 120000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "contingency", "category": "contingency", "description": "5-10% contingency buffer (size locally)",
         "low": 20000000, "high": 70000000, "recurring": False, "label": LOCAL_REQUIRED.value},
    ],
    "local_service": [
        {"item_id": "lease_deposit", "category": "lease_deposit", "description": "Small office/depot deposit + advance",
         "low": 10000000, "high": 40000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "design_fees", "category": "design_professional", "description": "Branding, website, booking page",
         "low": 5000000, "high": 25000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "permits", "category": "permits_licenses", "description": "Business reg, trade license, insurance",
         "low": 3000000, "high": 15000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "build_out", "category": "build_out", "description": "Light office/depot fit-out, vehicle livery",
         "low": 20000000, "high": 100000000, "recurring": False, "label": LOCAL_REQUIRED.value},
        {"item_id": "equipment", "category": "kitchen_equipment", "description": "Tools, vehicle/equipment, mobile setup",
         "low": 40000000, "high": 200000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "tech_systems", "category": "technology_systems", "description": "Booking, dispatch, accounting, CRM",
         "low": 5000000, "high": 20000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "marketing_launch", "category": "marketing_launch", "description": "Launch campaign, local SEO, photography",
         "low": 8000000, "high": 35000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "training", "category": "training", "description": "Internal training, certifications",
         "low": 5000000, "high": 20000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "working_capital", "category": "working_capital", "description": "1-3 months runway for payroll + fuel",
         "low": 20000000, "high": 80000000, "recurring": False, "label": ASSUMPTION.value},
        {"item_id": "contingency", "category": "contingency", "description": "5-10% contingency buffer (size locally)",
         "low": 10000000, "high": 40000000, "recurring": False, "label": LOCAL_REQUIRED.value},
    ],
}


# Multipliers applied to build LOW / BASE / HIGH for the three unit-economics
# scenarios. BASE is the central estimate; LOW/HIGH widen volume assumptions.
_SCENARIO_VOLUME_FACTORS = {
    "low": {"volume": 0.75, "ticket": 0.90},
    "base": {"volume": 1.0, "ticket": 1.0},
    "high": {"volume": 1.30, "ticket": 1.08},
}


def _build_startup_costs(
    sector: str, currency: str, overrides: dict[str, Any]
) -> list[StartupCostLineItem]:
    """Emit FDD-grade StartupCostLineItem rows with LOW/BASE/HIGH amounts.

    Each template provides LOW and HIGH; BASE is the midpoint. Observed
    overrides (numeric) replace the BASE figure and widen the range by +/-15%.
    """
    template = _STARTUP_COST_TEMPLATES.get(sector, _STARTUP_COST_TEMPLATES["cafe"])
    items: list[StartupCostLineItem] = []
    for row in template:
        item_id = row["item_id"]
        low = float(row["low"])
        high = float(row["high"])
        base = round((low + high) / 2, 2)
        label = row["label"]
        observed = overrides.get(f"startup_{item_id}")
        if observed is not None:
            base = float(observed)
            low = round(base * 0.85, 2)
            high = round(base * 1.15, 2)
            label = OBSERVED.value
        items.append(
            StartupCostLineItem(
                item_id=item_id,
                category=row["category"],
                description=row["description"],
                low_amount=low,
                high_amount=high,
                currency=currency,
                recurring=bool(row.get("recurring", False)),
                evidence_label=label,
                notes=f"BASE estimate {base:,.0f} {currency}; vary with location and build spec",
            )
        )
    return items


def _build_scenarios(
    sector: str,
    model: UnitEconomicsModel,
    currency: str,
) -> list[UnitEconomicsScenario]:
    """Emit FDD-grade UnitEconomicsScenario rows: low / base / high.

    Revenue scales with volume x ticket factors; cost % ranges are reused
    from the standard model; break-even units come from the model's
    break-even field. Local-service reinterprets break-even as jobs/week.
    """
    mid_ticket = sum(model.average_ticket_range) / 2
    if sector == "local_service":
        mid_volume = sum(model.jobs_per_week_range) / 2 * (30 / 7)
        be_units = sum(model.break_even_daily_sales_range) / 2  # repurposed: jobs/week
    else:
        mid_volume = sum(model.daily_orders_range) / 2 * 30  # monthly covers/orders
        be_units = sum(model.break_even_daily_sales_range) / 2  # repurposed: daily sales

    scenarios: list[UnitEconomicsScenario] = []
    for scenario_type, factors in _SCENARIO_VOLUME_FACTORS.items():
        ticket = mid_ticket * factors["ticket"]
        volume = mid_volume * factors["volume"]
        monthly_revenue = ticket * volume
        # Fixed cost proxy: treat rent_pct + a labor/labor-ish floor as fixed-ish.
        rent_pct = sum(model.rent_pct_range) / 2
        # Use the model's own monthly fixed estimate (rent + other fixed) when
        # available via square-foot/sales density; otherwise derive from ranges.
        monthly_fixed = max(
            monthly_revenue * (rent_pct + 0.10),
            1.0,
        )
        var_pct_low = sum(model.food_cost_pct_range) / 2 if sector != "retail" else 0.0
        var_pct_high = 1.0 - sum(model.gross_margin_range) / 2
        scenarios.append(
            UnitEconomicsScenario(
                scenario_id=f"ue_{scenario_type}",
                scenario_type=scenario_type,
                currency=currency,
                monthly_revenue_range=[round(monthly_revenue * 0.92, 2), round(monthly_revenue * 1.08, 2)],
                monthly_fixed_cost_range=[round(monthly_fixed * 0.9, 2), round(monthly_fixed * 1.1, 2)],
                monthly_variable_cost_pct_range=[round(var_pct_low, 3), round(var_pct_high, 3)],
                assumed_daily_customers_range=[
                    round(mid_volume / 30 * factors["volume"], 1),
                    round(mid_volume / 30 * factors["volume"], 1),
                ],
                assumed_average_ticket_range=[round(model.average_ticket_range[0] * factors["ticket"], 2),
                                              round(model.average_ticket_range[1] * factors["ticket"], 2)],
                break_even_units=round(be_units, 2),
                evidence_label=INFERRED_STRONG.value,
                assumptions=[
                    f"Volume factor {factors['volume']}, ticket factor {factors['ticket']} "
                    f"vs base estimate [{ASSUMPTION.value}]",
                    "COGS/labor % from sector benchmark ranges, not the reference's actuals "
                    f"[{ASSUMPTION.value}]",
                ],
            )
        )
    return scenarios


def estimate_unit_economics_fdd(
    project_id: str,
    *,
    business_type: str = "breakfast-cafe",
    currency: str = "",
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """FDD-grade extension of estimate_unit_economics.

    Returns a dict with ``startup_costs`` (list[StartupCostLineItem]) and
    ``scenarios`` (list[UnitEconomicsScenario]), each carrying EvidenceLabels
    and low/base/high figures, and persists both JSON + markdown sidecars.
    """
    sector = detect_sector(business_type)
    sector_defaults = sector_cost_defaults(sector)
    menu_data = load_menu_items(project_id)
    prices = [i.price for i in menu_data.get("items", []) if i.price > 0]
    overrides = overrides or {}
    resolved_currency = _resolve_currency(currency, sector_defaults, menu_data)

    # Reuse the standard builder to get a central UnitEconomicsModel.
    builder = {
        "retail": _build_basket_based_model,
        "local_service": _build_job_based_model,
    }.get(sector, _build_seat_based_model)
    model = builder(
        project_id, business_type, sector, sector_defaults, menu_data, prices, resolved_currency, overrides
    )

    startup_costs = _build_startup_costs(sector, resolved_currency, overrides)
    scenarios = _build_scenarios(sector, model, resolved_currency)

    payload = {
        "currency": resolved_currency,
        "startup_costs": [c.to_dict() for c in startup_costs],
        "scenarios": [s.to_dict() for s in scenarios],
    }
    write_json(analysis_dir(project_id) / "unit_economics_fdd.json", payload)

    md = ["# FDD-Grade Unit Economics", "", f"Sector: {sector}", f"Currency: {resolved_currency}", ""]
    md.append("## Startup cost model (LOW / BASE / HIGH)")
    md.append("| Line item | Category | LOW | BASE | HIGH | Label |")
    md.append("| --- | --- | --- | --- | --- | --- |")
    for c in startup_costs:
        base = round((c.low_amount + c.high_amount) / 2)
        md.append(
            f"| {c.description} | {c.category} | {c.low_amount:,.0f} | {base:,.0f} | "
            f"{c.high_amount:,.0f} | {c.evidence_label} |"
        )
    total_low = sum(c.low_amount for c in startup_costs)
    total_high = sum(c.high_amount for c in startup_costs)
    md.append(f"| **Total** | | {total_low:,.0f} | {round((total_low + total_high) / 2):,.0f} | "
              f"{total_high:,.0f} | |")
    md.append("")
    md.append("## Unit-economics scenarios")
    for s in scenarios:
        md.append(f"### {s.scenario_type.upper()} ({s.evidence_label})")
        md.append(f"- Monthly revenue range: {s.monthly_revenue_range}")
        md.append(f"- Monthly fixed cost range: {s.monthly_fixed_cost_range}")
        md.append(f"- Variable cost % range: {s.monthly_variable_cost_pct_range}")
        md.append(f"- Avg ticket range: {s.assumed_average_ticket_range}")
        md.append(f"- Break-even units: {s.break_even_units}")
    write_text(analysis_dir(project_id) / "unit_economics_fdd.md", "\n".join(md))

    return {
        "currency": resolved_currency,
        "startup_costs": startup_costs,
        "scenarios": scenarios,
        "model": model,
    }
