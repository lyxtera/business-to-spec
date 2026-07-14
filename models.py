"""Data models for business-to-spec projects."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Confidence(str, Enum):
    """Claim confidence labels (plan.md Section 5.3)."""

    OBSERVED = "observed"
    STRONGLY_INFERRED = "strongly_inferred"
    WEAKLY_INFERRED = "weakly_inferred"
    ASSUMPTION = "assumption"
    UNKNOWN = "unknown"


class ProjectStatus(str, Enum):
    """Project lifecycle status."""

    COLLECTING = "collecting"
    ANALYZING = "analyzing"
    GENERATING = "generating"
    VALIDATING = "validating"
    COMPLETE = "complete"
    ARCHIVED = "archived"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass
class ExtractedFact:
    fact_id: str
    claim: str
    field: str = ""
    evidence_quote: str = ""
    confidence: str = Confidence.OBSERVED.value
    confidence_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExtractedFact:
        return cls(
            fact_id=data["fact_id"],
            claim=data["claim"],
            field=data.get("field", ""),
            evidence_quote=data.get("evidence_quote", ""),
            confidence=data.get("confidence", Confidence.OBSERVED.value),
            confidence_score=float(data.get("confidence_score", 0.0)),
        )


@dataclass
class EvidenceItem:
    id: str
    project_id: str
    source_type: str
    source_name: str = ""
    url: str = ""
    title: str = ""
    captured_at: str = ""
    raw_text: str = ""
    raw_json: dict[str, Any] = field(default_factory=dict)
    extracted_facts: list[ExtractedFact] = field(default_factory=list)
    license_notes: str = "public page snapshot; do not copy text verbatim into final spec"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["extracted_facts"] = [f.to_dict() for f in self.extracted_facts]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceItem:
        facts = [
            ExtractedFact.from_dict(f) if isinstance(f, dict) else f
            for f in data.get("extracted_facts", [])
        ]
        return cls(
            id=data["id"],
            project_id=data["project_id"],
            source_type=data["source_type"],
            source_name=data.get("source_name", ""),
            url=data.get("url", ""),
            title=data.get("title", ""),
            captured_at=data.get("captured_at", ""),
            raw_text=data.get("raw_text", ""),
            raw_json=data.get("raw_json") or {},
            extracted_facts=facts,
            license_notes=data.get(
                "license_notes",
                "public page snapshot; do not copy text verbatim into final spec",
            ),
        )


@dataclass
class Project:
    project_id: str
    reference_business: str
    business_type: str
    reference_location: str = ""
    target_location: str = ""
    reference_urls: list[str] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    status: str = ProjectStatus.COLLECTING.value
    depth: str = "standard"
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        return cls(
            project_id=data["project_id"],
            reference_business=data["reference_business"],
            business_type=data["business_type"],
            reference_location=data.get("reference_location", ""),
            target_location=data.get("target_location", ""),
            reference_urls=list(data.get("reference_urls") or []),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            status=data.get("status", ProjectStatus.COLLECTING.value),
            depth=data.get("depth", "standard"),
            active=bool(data.get("active", True)),
        )


@dataclass
class MenuItem:
    name: str
    category: str = "other"
    description: str = ""
    price: float = 0.0
    currency: str = "unknown"
    source_ids: list[str] = field(default_factory=list)
    photo_present: bool = False
    review_mentions: int = 0
    estimated_food_cost_pct_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    estimated_contribution_margin_range: list[float] = field(
        default_factory=lambda: [0.0, 0.0]
    )
    role: str = "core"
    confidence: str = Confidence.UNKNOWN.value
    # Kasavana menu-engineering matrix quadrant: star|plowhorse|puzzle|dog|unclassified.
    # "unclassified" until enough review-based popularity signal exists.
    kasavana_quadrant: str = "unclassified"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MenuItem:
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


@dataclass
class UnitEconomicsModel:
    currency: str = "unknown"
    average_ticket_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    daily_orders_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    gross_margin_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    food_cost_pct_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    beverage_cost_pct_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    labor_cost_pct_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    rent_pct_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    seat_count_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    seat_turns_by_daypart: dict[str, list[float]] = field(default_factory=dict)
    break_even_daily_sales_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    # Universal footprint metric (plan.md sec. 6.10): applicable to any
    # sector with a physical footprint (cafe/restaurant/retail).
    square_feet_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    sales_per_square_foot_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    # Retail-specific (basket/inventory model instead of seat/food-cost model).
    basket_size_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    inventory_turns_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    # Local-service-specific (job-based model instead of seat/order model).
    jobs_per_week_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    service_area_radius_km_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    avg_travel_time_minutes_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    assumptions: list[str] = field(default_factory=list)
    unknowns: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UnitEconomicsModel:
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


# ---------------------------------------------------------------------------
# FDD-grade models (Franchise Disclosure Document depth reconstruction)
# ---------------------------------------------------------------------------


class EvidenceLabel(str, Enum):
    """Evidence-confidence labels for FDD-grade reconstruction claims.

    Each claim/field in an FDD-grade spec is tagged with one of these labels
    so a reader can tell exactly how much weight to put on it:

    * OBSERVED        - directly seen on the reference business (menu price,
                        signed lease, posted hours). Highest weight.
    * INFERRED_STRONG - strongly implied by multiple independent signals
                        (e.g. POS system inferred from review photos + job
                        posts). High weight.
    * INFERRED_WEAK   - plausibly implied by a single weak signal. Medium weight.
    * ASSUMPTION      - standard industry assumption plugged in where no
                        evidence exists (not observed at the reference).
    * LOCAL_REQUIRED  - cannot be known without local fieldwork; must be
                        collected on-site before opening (permits, utility
                        rates, exact lease terms).
    * UNKNOWN         - no signal at all; left blank rather than guessed.
    """

    OBSERVED = "observed"
    INFERRED_STRONG = "inferred_strong"
    INFERRED_WEAK = "inferred_weak"
    ASSUMPTION = "assumption"
    LOCAL_REQUIRED = "local_required"
    UNKNOWN = "unknown"


# Bare-named module constants so the labels can be referenced directly
# (``OBSERVED``) as well as via the enum (``EvidenceLabel.OBSERVED``).
OBSERVED = EvidenceLabel.OBSERVED
INFERRED_STRONG = EvidenceLabel.INFERRED_STRONG
INFERRED_WEAK = EvidenceLabel.INFERRED_WEAK
ASSUMPTION = EvidenceLabel.ASSUMPTION
LOCAL_REQUIRED = EvidenceLabel.LOCAL_REQUIRED
UNKNOWN = EvidenceLabel.UNKNOWN


@dataclass
class StartupCostLineItem:
    """A single line in the FDD-style startup-cost table.

    Costs are stored as a low/high range in the given currency because public
    reconstruction rarely yields a single exact figure. ``recurring`` marks
    whether the cost is a one-time opening cost or an ongoing monthly cost.
    """

    item_id: str
    category: str = "other"
    description: str = ""
    low_amount: float = 0.0
    high_amount: float = 0.0
    currency: str = "unknown"
    recurring: bool = False
    evidence_label: str = EvidenceLabel.UNKNOWN.value
    evidence_refs: list[str] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StartupCostLineItem:
        return cls(
            item_id=data["item_id"],
            category=data.get("category", "other"),
            description=data.get("description", ""),
            low_amount=float(data.get("low_amount", 0.0)),
            high_amount=float(data.get("high_amount", 0.0)),
            currency=data.get("currency", "unknown"),
            recurring=bool(data.get("recurring", False)),
            evidence_label=data.get("evidence_label", EvidenceLabel.UNKNOWN.value),
            evidence_refs=list(data.get("evidence_refs") or []),
            notes=data.get("notes", ""),
        )


@dataclass
class SiteCriteria:
    """A criterion the recreated business must satisfy when selecting a site.

    Numeric criteria carry optional ``min_value``/``max_value`` with a ``unit``;
    purely qualitative criteria leave those blank and use ``requirement`` text.
    ``weight`` (0..1) captures relative importance for site scoring.
    """

    criterion_id: str
    name: str = ""
    description: str = ""
    requirement: str = ""
    min_value: float = 0.0
    max_value: float = 0.0
    unit: str = ""
    weight: float = 0.0
    evidence_label: str = EvidenceLabel.UNKNOWN.value
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SiteCriteria:
        return cls(
            criterion_id=data["criterion_id"],
            name=data.get("name", ""),
            description=data.get("description", ""),
            requirement=data.get("requirement", ""),
            min_value=float(data.get("min_value", 0.0)),
            max_value=float(data.get("max_value", 0.0)),
            unit=data.get("unit", ""),
            weight=float(data.get("weight", 0.0)),
            evidence_label=data.get("evidence_label", EvidenceLabel.UNKNOWN.value),
            notes=data.get("notes", ""),
        )


@dataclass
class OperatingStackItem:
    """A software/hardware system the business runs on day to day.

    Covers POS, payments, payroll, inventory, scheduling, loyalty, online
    ordering, accounting, etc. Costs are split into one-time and monthly ranges.
    """

    item_id: str
    category: str = "other"
    name: str = ""
    function: str = ""
    one_time_cost_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    monthly_cost_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    required: bool = True
    evidence_label: str = EvidenceLabel.UNKNOWN.value
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OperatingStackItem:
        return cls(
            item_id=data["item_id"],
            category=data.get("category", "other"),
            name=data.get("name", ""),
            function=data.get("function", ""),
            one_time_cost_range=list(data.get("one_time_cost_range") or [0.0, 0.0]),
            monthly_cost_range=list(data.get("monthly_cost_range") or [0.0, 0.0]),
            required=bool(data.get("required", True)),
            evidence_label=data.get("evidence_label", EvidenceLabel.UNKNOWN.value),
            notes=data.get("notes", ""),
        )


@dataclass
class SOPItem:
    """A standard operating procedure the business follows.

    ``steps`` is an ordered checklist; ``frequency`` is daily/weekly/as-needed;
    ``owner_role`` names the role accountable for it.
    """

    sop_id: str
    area: str = "general"
    title: str = ""
    steps: list[str] = field(default_factory=list)
    frequency: str = "as_needed"
    owner_role: str = ""
    evidence_label: str = EvidenceLabel.UNKNOWN.value
    source_ref: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SOPItem:
        return cls(
            sop_id=data["sop_id"],
            area=data.get("area", "general"),
            title=data.get("title", ""),
            steps=list(data.get("steps") or []),
            frequency=data.get("frequency", "as_needed"),
            owner_role=data.get("owner_role", ""),
            evidence_label=data.get("evidence_label", EvidenceLabel.UNKNOWN.value),
            source_ref=data.get("source_ref", ""),
        )


@dataclass
class UnitEconomicsScenario:
    """One projection of unit economics: low / base / high.

    Mirrors the FDD item-19-style financial performance representation but keeps
    every figure as a range because reconstruction is never exact.
    """

    scenario_id: str
    scenario_type: str = "base"
    currency: str = "unknown"
    monthly_revenue_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    monthly_fixed_cost_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    monthly_variable_cost_pct_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    assumed_daily_customers_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    assumed_average_ticket_range: list[float] = field(default_factory=lambda: [0.0, 0.0])
    break_even_units: float = 0.0
    evidence_label: str = EvidenceLabel.UNKNOWN.value
    assumptions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UnitEconomicsScenario:
        return cls(
            scenario_id=data["scenario_id"],
            scenario_type=data.get("scenario_type", "base"),
            currency=data.get("currency", "unknown"),
            monthly_revenue_range=list(data.get("monthly_revenue_range") or [0.0, 0.0]),
            monthly_fixed_cost_range=list(data.get("monthly_fixed_cost_range") or [0.0, 0.0]),
            monthly_variable_cost_pct_range=list(
                data.get("monthly_variable_cost_pct_range") or [0.0, 0.0]
            ),
            assumed_daily_customers_range=list(
                data.get("assumed_daily_customers_range") or [0.0, 0.0]
            ),
            assumed_average_ticket_range=list(
                data.get("assumed_average_ticket_range") or [0.0, 0.0]
            ),
            break_even_units=float(data.get("break_even_units", 0.0)),
            evidence_label=data.get("evidence_label", EvidenceLabel.UNKNOWN.value),
            assumptions=list(data.get("assumptions") or []),
        )


@dataclass
class OpeningPlaybookStep:
    """A single sequenced step in the opening runbook.

    Built from a SOPItem or OperatingStackItem; carries the source item's
    evidence label so the operator can see how confident each step is.
    ``sequence`` orders steps within their ``phase``; ``source_type`` is one
    of ``sop`` / ``operating_stack`` / ``derived``.
    """

    step_id: str
    phase: str = ""
    title: str = ""
    detail: str = ""
    sequence: int = 0
    source_type: str = "derived"
    source_ref: str = ""
    owner_role: str = ""
    checklist: list[str] = field(default_factory=list)
    evidence_label: str = EvidenceLabel.UNKNOWN.value

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OpeningPlaybookStep:
        return cls(
            step_id=data["step_id"],
            phase=data.get("phase", ""),
            title=data.get("title", ""),
            detail=data.get("detail", ""),
            sequence=int(data.get("sequence", 0)),
            source_type=data.get("source_type", "derived"),
            source_ref=data.get("source_ref", ""),
            owner_role=data.get("owner_role", ""),
            checklist=list(data.get("checklist") or []),
            evidence_label=data.get("evidence_label", EvidenceLabel.UNKNOWN.value),
        )


@dataclass
class OpeningPlaybook:
    """Ordered opening runbook assembled from SOPs and the operating stack.

    Phases are produced in opening-order: stand up systems, then pre-opening
    SOPs, opening-day procedures, daily operations, weekly/recurring, closing.
    Missing SOP/stack data is reflected by UNKNOWN-labeled derived steps rather
    than fabricated procedure text.
    """

    playbook_id: str
    project_id: str
    reference_business: str = ""
    business_type: str = ""
    generated_at: str = ""
    phases: list[str] = field(default_factory=list)
    steps: list[OpeningPlaybookStep] = field(default_factory=list)
    coverage_pct: float = 0.0
    unknowns: list[str] = field(default_factory=list)
    evidence_summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["steps"] = [s.to_dict() for s in self.steps]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OpeningPlaybook:
        return cls(
            playbook_id=data["playbook_id"],
            project_id=data["project_id"],
            reference_business=data.get("reference_business", ""),
            business_type=data.get("business_type", ""),
            generated_at=data.get("generated_at", ""),
            phases=list(data.get("phases") or []),
            steps=[
                OpeningPlaybookStep.from_dict(s) if isinstance(s, dict) else s
                for s in data.get("steps", [])
            ],
            coverage_pct=float(data.get("coverage_pct", 0.0)),
            unknowns=list(data.get("unknowns") or []),
            evidence_summary=dict(data.get("evidence_summary") or {}),
        )


@dataclass
class FDDGradeSpec:
    """Top-level FDD-grade reconstruction spec aggregating all sub-models.

    This is the deliverable that downstream writers render into the 29-section
    franchise-style spec document. ``coverage_pct`` is the share of fields that
    are OBSERVED or INFERRED (i.e. not ASSUMPTION/LOCAL_REQUIRED/UNKNOWN), and
    ``evidence_summary`` is a count of fields by EvidenceLabel.
    """

    spec_id: str
    project_id: str
    reference_business: str = ""
    business_type: str = ""
    generated_at: str = ""
    startup_costs: list[StartupCostLineItem] = field(default_factory=list)
    site_criteria: list[SiteCriteria] = field(default_factory=list)
    operating_stack: list[OperatingStackItem] = field(default_factory=list)
    sops: list[SOPItem] = field(default_factory=list)
    unit_economics_scenarios: list[UnitEconomicsScenario] = field(default_factory=list)
    coverage_pct: float = 0.0
    unknowns: list[str] = field(default_factory=list)
    evidence_summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["startup_costs"] = [c.to_dict() for c in self.startup_costs]
        data["site_criteria"] = [c.to_dict() for c in self.site_criteria]
        data["operating_stack"] = [c.to_dict() for c in self.operating_stack]
        data["sops"] = [c.to_dict() for c in self.sops]
        data["unit_economics_scenarios"] = [c.to_dict() for c in self.unit_economics_scenarios]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FDDGradeSpec:
        return cls(
            spec_id=data["spec_id"],
            project_id=data["project_id"],
            reference_business=data.get("reference_business", ""),
            business_type=data.get("business_type", ""),
            generated_at=data.get("generated_at", ""),
            startup_costs=[
                StartupCostLineItem.from_dict(c) if isinstance(c, dict) else c
                for c in data.get("startup_costs", [])
            ],
            site_criteria=[
                SiteCriteria.from_dict(c) if isinstance(c, dict) else c
                for c in data.get("site_criteria", [])
            ],
            operating_stack=[
                OperatingStackItem.from_dict(c) if isinstance(c, dict) else c
                for c in data.get("operating_stack", [])
            ],
            sops=[
                SOPItem.from_dict(c) if isinstance(c, dict) else c
                for c in data.get("sops", [])
            ],
            unit_economics_scenarios=[
                UnitEconomicsScenario.from_dict(c) if isinstance(c, dict) else c
                for c in data.get("unit_economics_scenarios", [])
            ],
            coverage_pct=float(data.get("coverage_pct", 0.0)),
            unknowns=list(data.get("unknowns") or []),
            evidence_summary=dict(data.get("evidence_summary") or {}),
        )
