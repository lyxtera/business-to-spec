"""Service blueprint generation for physical businesses."""

from __future__ import annotations

from typing import Any

from ..models import Confidence
from ..storage import analysis_dir, write_text
from .sector import detect_sector

CAFE_STAGES = [
    "discovery",
    "arrival",
    "queue_or_seating",
    "order",
    "await",
    "consume",
    "pay_or_close",
    "repeat",
]

CAFE_BACKSTAGE = [
    "opening_prep",
    "station_setup",
    "order_intake",
    "ticket_routing",
    "coffee_station",
    "hot_line",
    "assembly",
    "expediting",
    "service_recovery",
    "cleaning_reset",
    "inventory_close",
]


def _stage_rows(sector: str) -> list[dict[str, str]]:
    if sector == "restaurant":
        return [
            {"stage": "discovery", "customer": "Finds venue online or via referral", "frontstage": "Website/maps listing visible", "backstage": "Marketing and listing upkeep", "support": "POS, reservation system"},
            {"stage": "arrival", "customer": "Arrives and checks in", "frontstage": "Host greeting", "backstage": "Reservation list, table status", "support": "Reservation platform"},
            {"stage": "order", "customer": "Orders food and drinks", "frontstage": "Server or QR menu", "backstage": "Ticket to kitchen", "support": "POS/KDS"},
            {"stage": "await", "customer": "Waits for food", "frontstage": "Table service or pickup alert", "backstage": "Kitchen line execution", "support": "Kitchen display"},
            {"stage": "consume", "customer": "Eats meal", "frontstage": "Service check-ins", "backstage": "Refill prep, recovery", "support": "Service standards"},
            {"stage": "pay_or_close", "customer": "Pays and leaves", "frontstage": "Bill presentation", "backstage": "Payment settlement", "support": "POS/payment gateway"},
            {"stage": "repeat", "customer": "Returns or recommends", "frontstage": "Loyalty/review prompt", "backstage": "Feedback loop", "support": "CRM/reviews"},
        ]
    if sector == "retail":
        return [
            {"stage": "discovery", "customer": "Finds store online or walks by", "frontstage": "Signage and window display", "backstage": "Merchandising plan", "support": "Inventory system"},
            {"stage": "arrival", "customer": "Enters store", "frontstage": "Greeting or self-serve entry", "backstage": "Staff positioning", "support": "Footfall tracking"},
            {"stage": "order", "customer": "Browses and selects products", "frontstage": "Product presentation", "backstage": "Stock replenishment", "support": "POS"},
            {"stage": "pay_or_close", "customer": "Checks out", "frontstage": "Cashier or self-checkout", "backstage": "Payment and bagging", "support": "POS"},
            {"stage": "repeat", "customer": "Returns or refers", "frontstage": "Loyalty program", "backstage": "CRM", "support": "Email/SMS"},
        ]
    if sector == "local_service":
        return [
            {"stage": "inquiry", "customer": "Finds provider online or by referral and asks about the job", "frontstage": "Website/reviews/phone visible; intake form or call", "backstage": "SEO/listings upkeep; lead intake", "support": "Booking page, CRM lead capture"},
            {"stage": "quote", "customer": "Describes the job and receives a price/scope estimate", "frontstage": "Quote call, on-site estimate, or online quote form", "backstage": "Scoping, pricing rules, travel-time estimate", "support": "Quoting tool/CRM"},
            {"stage": "booking", "customer": "Confirms scope and books a time slot", "frontstage": "Booking confirmation, deposit if required", "backstage": "Dispatch scheduling, technician/route assignment", "support": "Booking/scheduling system, calendar"},
            {"stage": "pre_service", "customer": "Receives reminders and prep instructions", "frontstage": "Confirmation/reminder messages", "backstage": "Route planning, parts/equipment staging", "support": "SMS/email automation"},
            {"stage": "service_delivery", "customer": "Receives the service on-site or remotely", "frontstage": "Technician arrival, on-site work, customer check-ins", "backstage": "Technician execution against checklist/SOP", "support": "Job checklists, mobile app"},
            {"stage": "pay_or_close", "customer": "Reviews completed work and pays", "frontstage": "Walkthrough, invoice/receipt", "backstage": "Billing, warranty/guarantee logging", "support": "Payment system, invoicing"},
            {"stage": "follow_up", "customer": "Leaves a review, rebooks, or refers others", "frontstage": "Review request, loyalty/referral offer", "backstage": "Retention outreach, satisfaction check-in", "support": "CRM, review-request automation"},
        ]

    return [
        {"stage": "discovery", "customer": "Finds cafe via maps, social, or walk-by", "frontstage": "Visible signage and queue", "backstage": "Listing and content upkeep", "support": "Google Business Profile, Instagram"},
        {"stage": "arrival", "customer": "Arrives and scans seating/queue", "frontstage": "Host or self-seating cues", "backstage": "Floor reset and table turn", "support": "Reservation/queue if used"},
        {"stage": "queue_or_seating", "customer": "Waits or chooses table", "frontstage": "Queue display or seating guide", "backstage": "Seating map and turnover", "support": "POS/table numbers"},
        {"stage": "order", "customer": "Orders at counter or table", "frontstage": "Menu board or QR", "backstage": "Ticket creation", "support": "POS/printers/KDS"},
        {"stage": "await", "customer": "Waits for drinks/food", "frontstage": "Pickup call or table delivery", "backstage": "Barista/hot line execution", "support": "KDS/expediter"},
        {"stage": "consume", "customer": "Eats/drinks on-site or takeaway", "frontstage": "Refills and service recovery", "backstage": "Prep and dishwashing", "support": "SOPs"},
        {"stage": "pay_or_close", "customer": "Pays and leaves", "frontstage": "Receipt and farewell", "backstage": "Settlement and reset", "support": "POS/payment"},
        {"stage": "repeat", "customer": "Returns for morning routine or brunch", "frontstage": "Recognition/loyalty", "backstage": "Quality consistency", "support": "Reviews/loyalty"},
    ]


def build_service_blueprint(
    project_id: str,
    *,
    business_type: str = "breakfast-cafe",
    bottlenecks: list[str] | None = None,
) -> dict[str, Any]:
    sector = detect_sector(business_type)
    rows = _stage_rows(sector)
    default_failure_points = {
        "cafe": ["queue_or_wait_time", "espresso_throughput", "seating_capacity"],
        "restaurant": ["kitchen_ticket_times", "table_turn_rate", "delivery_order_disruption"],
        "retail": ["checkout_wait_time", "stockouts", "fitting_room_bottleneck"],
        "local_service": ["booking_lead_time", "technician_availability", "travel_time_between_jobs"],
    }
    default_validation_gaps = {
        "cafe": [
            "Peak-hour queue tolerance",
            "Actual seat count and turns",
            "Back-of-house throughput at rush",
        ],
        "restaurant": [
            "Table turn times at peak service",
            "Kitchen ticket time distribution",
            "Delivery platform order share",
        ],
        "retail": [
            "Peak footfall and checkout queue length",
            "Stock replenishment cadence",
            "Basket size and conversion rate",
        ],
        "local_service": [
            "Booking lead time and no-show rate",
            "Technician utilization and travel time",
            "Service-area radius and dispatch cost",
        ],
    }
    blueprint = {
        "business_type": business_type,
        "sector": sector,
        "stages": CAFE_STAGES if sector == "cafe" else [r["stage"] for r in rows],
        "backstage_layers": CAFE_BACKSTAGE if sector == "cafe" else ["prep", "execution", "recovery", "close"],
        "rows": rows,
        "failure_points": bottlenecks or default_failure_points.get(sector, default_failure_points["cafe"]),
        "field_validation_gaps": default_validation_gaps.get(sector, default_validation_gaps["cafe"]),
        "confidence": Confidence.WEAKLY_INFERRED.value,
    }

    md = ["# Service Blueprint", "", f"Business type: {business_type}", ""]
    md.append("| Stage | Customer | Frontstage | Backstage | Support |")
    md.append("| --- | --- | --- | --- | --- |")
    for row in rows:
        md.append(
            f"| {row['stage']} | {row['customer']} | {row['frontstage']} | {row['backstage']} | {row['support']} |"
        )
    md.append("")
    md.append("## Failure Points")
    for fp in blueprint["failure_points"]:
        md.append(f"- {fp}")
    md.append("")
    md.append("## Field Validation Gaps")
    for gap in blueprint["field_validation_gaps"]:
        md.append(f"- {gap} [{Confidence.UNKNOWN.value}]")

    write_text(analysis_dir(project_id) / "service_blueprint.md", "\n".join(md))
    return blueprint
