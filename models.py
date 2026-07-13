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
