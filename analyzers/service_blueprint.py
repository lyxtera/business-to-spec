"""Service blueprint generation for physical businesses."""

from __future__ import annotations

from typing import Any

from ..models import (
    ASSUMPTION,
    Confidence,
    INFERRED_WEAK,
    LOCAL_REQUIRED,
    SOPItem,
)
from ..storage import analysis_dir, write_json, write_text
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


# ---------------------------------------------------------------------------
# FDD-grade SOP bundle
# ---------------------------------------------------------------------------


# Generic SOP outlines per operations-manual coverage area. Steps are generic,
# independently implementable actions; proprietary recipe steps and private
# checklists are NOT reproduced. Any detail needing local confirmation is
# flagged LOCAL_REQUIRED.
_SOP_OUTLINES: list[dict[str, Any]] = [
    {"area": "opening", "title": "Opening procedure", "frequency": "daily",
     "owner_role": "shift_lead", "label": INFERRED_WEAK.value,
     "steps": ["Unlock and disable alarm", "Lights and HVAC on", "Prep station start",
               "Station setup and calibration", "Open cash drawer / POS float"]},
    {"area": "prep", "title": "Prep / mise en place", "frequency": "daily",
     "owner_role": "prep_cook", "label": INFERRED_WEAK.value,
     "steps": ["Pull par-level items", "Batch prep to standard ratios", "Label and date",
               "Rotate stock FIFO", "Stage for service"]},
    {"area": "production", "title": "Production / order assembly", "frequency": "as_needed",
     "owner_role": "line_cook", "label": INFERRED_WEAK.value,
     "steps": ["Receive ticket / order", "Assemble to spec", "Quality check",
               "Plate or package", "Hand off to service"]},
    {"area": "service", "title": "Service / customer recovery", "frequency": "as_needed",
     "owner_role": "barista", "label": INFERRED_WEAK.value,
     "steps": ["Greet customer", "Take order", "Take payment", "Deliver handoff",
               "Recover from complaints per policy"]},
    {"area": "cleaning", "title": "Cleaning / sanitation", "frequency": "as_needed",
     "owner_role": "utility", "label": INFERRED_WEAK.value,
     "steps": ["Continuous clean during service", "Deep clean on schedule",
               "Sanitization logs", "Waste removal"]},
    {"area": "inventory", "title": "Inventory receiving & counting", "frequency": "as_needed",
     "owner_role": "prep_cook", "label": LOCAL_REQUIRED.value,
     "steps": ["Receive and check against PO", "Store to temp zones", "Par check",
               "Count and log", "Record waste"]},
    {"area": "ordering", "title": "Ordering / reorder", "frequency": "as_needed",
     "owner_role": "manager", "label": LOCAL_REQUIRED.value,
     "steps": ["Check par levels", "Contact approved supplier", "Raise PO",
               "Manager approval", "Schedule delivery"]},
    {"area": "training", "title": "Training & onboarding", "frequency": "as_needed",
     "owner_role": "manager", "label": ASSUMPTION.value,
     "steps": ["Role checklist onboarding", "Shadow shifts", "Sign-off per station",
               "Refresher cadence"]},
    {"area": "incident", "title": "Incident response", "frequency": "as_needed",
     "owner_role": "manager", "label": ASSUMPTION.value,
     "steps": ["Assess (injury/fire/outage/PR/food-safety)", "Contain and escalate",
               "Log incident", "Notify authorities if required", "Debrief"]},
    {"area": "cash_pos", "title": "Cash / POS closeout", "frequency": "daily",
     "owner_role": "shift_lead", "label": INFERRED_WEAK.value,
     "steps": ["Reconcile tenders", "Apply discounts/refunds per policy", "Closeout report",
               "Deposit", "Manager review"]},
    {"area": "closing", "title": "Closing procedure", "frequency": "daily",
     "owner_role": "shift_lead", "label": INFERRED_WEAK.value,
     "steps": ["Breakdown stations", "Final clean", "Secure equipment", "Lock and arm alarm",
               "Handover notes"]},
]


def build_service_blueprint_sops(
    project_id: str, *, business_type: str = "breakfast-cafe"
) -> list[SOPItem]:
    """FDD-grade SOP bundle builder.

    Emits a list[SOPItem] covering opening, prep, production, service,
    cleaning, inventory, ordering, training, incident, cash/POS, and closing.
    Steps are generic and non-infringing; every item carries an EvidenceLabel.
    """
    sector = detect_sector(business_type)
    items: list[SOPItem] = []
    for idx, outline in enumerate(_SOP_OUTLINES):
        items.append(
            SOPItem(
                sop_id=f"sop_{idx + 1:02d}",
                area=outline["area"],
                title=f"[{sector.title()}] {outline['title']}",
                steps=list(outline["steps"]),
                frequency=outline["frequency"],
                owner_role=outline["owner_role"],
                evidence_label=outline["label"],
                source_ref=f"operations_manual_coverage.md#{outline['area']}",
            )
        )

    payload = {"sector": sector, "sops": [i.to_dict() for i in items]}
    write_json(analysis_dir(project_id) / "service_blueprint_sops_fdd.json", payload)

    md = ["# FDD-Grade SOP Bundle", "", f"Sector: {sector}", ""]
    for i in items:
        md.append(f"## {i.title} ({i.evidence_label})")
        md.append(f"- Area: {i.area} | Frequency: {i.frequency} | Owner: {i.owner_role}")
        for step in i.steps:
            md.append(f"  - {step}")
        md.append("")
    write_text(analysis_dir(project_id) / "service_blueprint_sops_fdd.md", "\n".join(md))
    return items
