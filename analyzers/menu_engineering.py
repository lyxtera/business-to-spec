"""Menu extraction and menu engineering for cafe/restaurant projects."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..config import get_plugin_root
from ..models import (
    ASSUMPTION,
    Confidence,
    INFERRED_STRONG,
    INFERRED_WEAK,
    MenuItem,
    OBSERVED,
    UNKNOWN,
)
from ..storage import normalized_dir, write_json, write_text

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "coffee": ("espresso", "latte", "cappuccino", "flat white", "americano", "macchiato", "mocha", "coffee", "cold brew"),
    "breakfast_main": ("eggs", "breakfast", "pancake", "waffle", "omelette", "benedict", "bowl", "granola", "acai"),
    "toast": ("toast", "sandwich", "bagel", "croissant"),
    "pastry": ("muffin", "scone", "danish", "pastry", "cake", "brownie"),
    "drink": ("juice", "smoothie", "tea", "matcha", "lemonade", "water", "soda", "shake"),
    "side": ("side", "fries", "salad", "fruit"),
    "bundle": ("combo", "set", "bundle", "meal"),
}

PRICE_PATTERNS = [
    re.compile(r"(?:IDR|Rp\.?)\s*([\d.,]+)\s*(?:k|K)?", re.I),
    re.compile(r"\$\s*([\d.,]+)"),
    re.compile(r"([\d.,]+)\s*(?:k|K)\b"),
    re.compile(r"([\d.,]+)\s*(?:USD|EUR|GBP|AUD)\b", re.I),
    re.compile(r"(?<!\d)([\d]{2,6})(?:\s*(?:IDR|Rp))?", re.I),
]

CATEGORY_HEADER = re.compile(r"^(?:#{1,3}\s*)?([A-Z][A-Za-z\s/&-]{2,40})(?:\s*[-–—:])?\s*$")
ITEM_LINE = re.compile(
    r"^(.{3,80}?)\s+(?:[-–—\.]{1,3}\s*)?"
    r"(?:\$\s*[\d.,]+|[\d.,]+\s*[kK]|(?:IDR|Rp\.?)\s*[\d.,]+|[\d.,]+)\s*$",
    re.I,
)


def _plugin_data_path(name: str) -> Path:
    return get_plugin_root() / "data" / name


def _default_food_cost_range(category: str) -> list[float]:
    defaults = {
        "coffee": [0.12, 0.22],
        "breakfast_main": [0.22, 0.35],
        "toast": [0.18, 0.30],
        "pastry": [0.20, 0.32],
        "drink": [0.15, 0.28],
        "side": [0.18, 0.30],
        "bundle": [0.25, 0.38],
    }
    return defaults.get(category, [0.22, 0.35])


def detect_category(name: str, description: str = "", header: str = "") -> str:
    text = f"{header} {name} {description}".lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return category
    if header:
        h = header.lower()
        if "coffee" in h or "drink" in h or "beverage" in h:
            return "coffee" if "coffee" in h else "drink"
        if "breakfast" in h or "brunch" in h:
            return "breakfast_main"
        if "pastry" in h or "bakery" in h:
            return "pastry"
    return "other"


def parse_price(text: str, currency_hint: str = "") -> tuple[float, str]:
    for pattern in PRICE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        raw = match.group(1).replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            continue
        if "k" in text.lower() and value < 1000:
            value *= 1000
        currency = currency_hint.upper() if currency_hint else "unknown"
        if re.search(r"IDR|Rp", text, re.I):
            currency = "IDR"
        elif "$" in text:
            currency = "USD"
        elif re.search(r"\bEUR\b", text, re.I):
            currency = "EUR"
        elif re.search(r"\bGBP\b", text, re.I):
            currency = "GBP"
        return value, currency
    return 0.0, currency_hint.upper() if currency_hint else "unknown"


def infer_item_role(category: str, price: float, name: str) -> str:
    name_l = name.lower()
    if category == "coffee" or "signature" in name_l:
        return "margin_engine" if category == "coffee" else "differentiator"
    if category in {"breakfast_main", "toast"}:
        return "core"
    if category == "pastry":
        return "margin_engine"
    if category == "bundle":
        return "traffic_driver"
    if price <= 0:
        return "unknown"
    return "core"


def extract_menu_items(
    text: str,
    *,
    currency_hint: str = "",
    business_type: str = "cafe",
    source_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Extract menu items, categories, and price bands from plain text."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    current_header = ""
    items: list[MenuItem] = []
    uncertainties: list[str] = []

    for line in lines:
        header_match = CATEGORY_HEADER.match(line)
        if header_match and not ITEM_LINE.match(line):
            current_header = header_match.group(1).strip()
            continue

        price, currency = parse_price(line, currency_hint)
        name = line
        description = ""
        item_match = ITEM_LINE.match(line)
        if item_match:
            name = item_match.group(1).strip(" .-–—")
            price, currency = parse_price(line, currency_hint)
        elif price <= 0:
            if len(line) > 80 or line.count(" ") > 12:
                continue
            name = line.strip(" .-–—")

        if len(name) < 3:
            continue

        category = detect_category(name, description, current_header)
        role = infer_item_role(category, price, name)
        food_cost = _default_food_cost_range(category)
        margin_low = max(0.0, 1.0 - food_cost[1])
        margin_high = max(0.0, 1.0 - food_cost[0])

        items.append(
            MenuItem(
                name=name,
                category=category,
                description=description,
                price=price,
                currency=currency,
                source_ids=list(source_ids or []),
                estimated_food_cost_pct_range=food_cost,
                estimated_contribution_margin_range=[round(margin_low, 2), round(margin_high, 2)],
                role=role,
                # A regex-parsed price is a strong signal the item/price pair
                # exists, but OCR/formatting noise means it is not a verified
                # observation until cross-checked against source raw_json.
                confidence=Confidence.STRONGLY_INFERRED.value if price > 0 else Confidence.WEAKLY_INFERRED.value,
            )
        )

    if not items:
        uncertainties.append("No menu items could be parsed from the provided text.")

    prices = [i.price for i in items if i.price > 0]
    price_bands: dict[str, list[float]] = {}
    if prices:
        for category in sorted({i.category for i in items}):
            cat_prices = [i.price for i in items if i.category == category and i.price > 0]
            if cat_prices:
                price_bands[category] = [min(cat_prices), max(cat_prices)]
        price_bands["overall"] = [min(prices), max(prices)]

    hero_items = [i.name for i in sorted(items, key=lambda x: x.price, reverse=True)[:3] if i.price > 0]
    if not hero_items:
        hero_items = [i.name for i in items[:3]]

    return {
        "items": items,
        "categories": sorted({i.category for i in items}),
        "price_bands": price_bands,
        "hero_items": hero_items,
        "addon_signals": [i.name for i in items if i.category in {"side", "pastry", "drink"}][:5],
        "bundle_signals": [i.name for i in items if i.category == "bundle" or "combo" in i.name.lower()],
        "uncertainties": uncertainties,
        "business_type": business_type,
    }


def classify_kasavana_matrix(items: list[MenuItem]) -> dict[str, Any]:
    """Classify menu items into the Kasavana menu-engineering matrix:

    - star:      popularity >= median AND margin >= median  (promote, protect)
    - plowhorse: popularity >= median AND margin <  median  (reprice or reduce cost)
    - puzzle:    popularity <  median AND margin >= median  (reposition/market harder)
    - dog:       popularity <  median AND margin <  median  (redesign or remove)

    Popularity uses `review_mentions` (populated by sync_menu_review_mentions).
    If no item has any review mentions yet, classification is skipped and every
    item is left/marked "unclassified" - there is no popularity signal to rank
    against, and a fabricated ranking would be a false-precision assumption.
    """
    priced = [i for i in items if i.price > 0]
    if not priced or not any(i.review_mentions > 0 for i in priced):
        for item in priced:
            item.kasavana_quadrant = "unclassified"
        return {
            "classified": False,
            "reason": "No review-mention popularity signal available yet; run b2s_mine_reviews first.",
            "counts": {"star": 0, "plowhorse": 0, "puzzle": 0, "dog": 0, "unclassified": len(priced)},
        }

    popularity = [i.review_mentions for i in priced]
    margins = [sum(i.estimated_contribution_margin_range) / 2 for i in priced]
    popularity_sorted = sorted(popularity)
    margin_sorted = sorted(margins)
    mid_pop = popularity_sorted[len(popularity_sorted) // 2]
    mid_margin = margin_sorted[len(margin_sorted) // 2]

    counts = {"star": 0, "plowhorse": 0, "puzzle": 0, "dog": 0, "unclassified": 0}
    for item, margin in zip(priced, margins):
        high_pop = item.review_mentions >= mid_pop
        high_margin = margin >= mid_margin
        if high_pop and high_margin:
            quadrant = "star"
        elif high_pop and not high_margin:
            quadrant = "plowhorse"
        elif not high_pop and high_margin:
            quadrant = "puzzle"
        else:
            quadrant = "dog"
        item.kasavana_quadrant = quadrant
        counts[quadrant] += 1

    return {"classified": True, "reason": "", "counts": counts}


def sync_menu_review_mentions(
    menu_items: list[MenuItem], review_product_mentions: list[dict[str, Any]]
) -> list[MenuItem]:
    """Populate MenuItem.review_mentions from b2s_mine_reviews product_mentions
    (case-insensitive substring match on name), then re-run Kasavana matrix
    classification. Call this after both extract_menu and mine_reviews have run.
    """
    mentions_by_theme = {m["theme"].lower(): m.get("count", 0) for m in review_product_mentions}
    for item in menu_items:
        name_l = item.name.lower()
        count = 0
        for theme, theme_count in mentions_by_theme.items():
            if theme in name_l or name_l in theme:
                count += theme_count
        item.review_mentions = count
    classify_kasavana_matrix(menu_items)
    return menu_items


def save_menu_items(project_id: str, result: dict[str, Any]) -> Path:
    path = normalized_dir(project_id) / "menu_items.json"
    payload = {
        "items": [i.to_dict() if isinstance(i, MenuItem) else i for i in result["items"]],
        "categories": result.get("categories", []),
        "price_bands": result.get("price_bands", {}),
        "hero_items": result.get("hero_items", []),
        "uncertainties": result.get("uncertainties", []),
    }
    write_json(path, payload)
    return path


def load_menu_items(project_id: str) -> dict[str, Any]:
    path = normalized_dir(project_id) / "menu_items.json"
    empty: dict[str, Any] = {"items": [], "categories": [], "price_bands": {}}
    if not path.exists():
        return empty
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # A corrupt menu_items.json must not crash downstream tools
        # (extract_menu, build_offer_map, estimate_unit_economics).
        return empty
    try:
        data["items"] = [MenuItem.from_dict(i) for i in data.get("items", [])]
    except (KeyError, TypeError):
        return empty
    return data


# ---------------------------------------------------------------------------
# FDD-grade menu model
# ---------------------------------------------------------------------------


@dataclass
class FDDMenuModel:
    """FDD-grade menu-engineering model: every item/category carries an
    EvidenceLabel and the whole model aggregates per-category price bands,
    role mix, and an explicit unknowns list for downstream spec rendering."""

    currency: str = "unknown"
    items: list[dict[str, Any]] = field(default_factory=list)
    category_price_bands: dict[str, list[float]] = field(default_factory=dict)
    role_mix: dict[str, int] = field(default_factory=dict)
    kasavana_counts: dict[str, int] = field(default_factory=dict)
    evidence_label: str = UNKNOWN
    unknowns: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FDDMenuModel:
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


def to_fdd_menu_model(project_id: str) -> FDDMenuModel:
    """Promote normalized menu_items.json into an FDD-grade menu model.

    Item-level evidence labels are inherited from the standard extraction
    (STRONGLY_INFERRED for price-parsed items, WEAKLY_INFERRED otherwise);
    for FDD-grade output those map onto the six-value EvidenceLabel set so
    every item carries an explicit label downstream.
    """
    data = load_menu_items(project_id)
    items = data.get("items", [])
    priced = [i for i in items if i.price > 0]

    fdd_items: list[dict[str, Any]] = []
    for i in items:
        # Map the legacy Confidence values onto the FDD-grade EvidenceLabel set.
        legacy = i.confidence
        if legacy == Confidence.OBSERVED.value:
            label = OBSERVED.value
        elif legacy == Confidence.STRONGLY_INFERRED.value:
            label = INFERRED_STRONG.value
        elif legacy == Confidence.WEAKLY_INFERRED.value:
            label = INFERRED_WEAK.value
        elif legacy == Confidence.UNKNOWN.value:
            label = UNKNOWN.value
        else:
            label = ASSUMPTION.value
        fdd_items.append(
            {
                "name": i.name,
                "category": i.category,
                "price": i.price,
                "currency": i.currency,
                "role": i.role,
                "kasavana_quadrant": i.kasavana_quadrant,
                "evidence_label": label,
                "source_ids": list(i.source_ids),
            }
        )

    category_price_bands: dict[str, list[float]] = {}
    for category in sorted({i.category for i in priced}):
        cat_prices = [i.price for i in priced if i.category == category]
        if cat_prices:
            category_price_bands[category] = [min(cat_prices), max(cat_prices)]
    role_mix: dict[str, int] = {}
    for i in items:
        role_mix[i.role] = role_mix.get(i.role, 0) + 1
    kasavana_counts = {
        "star": 0,
        "plowhorse": 0,
        "puzzle": 0,
        "dog": 0,
        "unclassified": 0,
    }
    for i in priced:
        q = i.kasavana_quadrant if i.kasavana_quadrant in kasavana_counts else "unclassified"
        kasavana_counts[q] += 1

    model = FDDMenuModel(
        currency=next((i.currency for i in items if i.currency != "unknown"), "unknown"),
        items=fdd_items,
        category_price_bands=category_price_bands,
        role_mix=role_mix,
        kasavana_counts=kasavana_counts,
        evidence_label=OBSERVED.value if priced else UNKNOWN.value,
        unknowns=[
            "Exact recipe formulations and portion specs are proprietary and not reproduced "
            "[UNKNOWN]",
            "True food cost % per item requires supplier quotes [LOCAL_REQUIRED]",
            "Actual menu popularity by SKU requires review-mention signal (run b2s_mine_reviews) "
            f"[{UNKNOWN.value}]",
        ],
    )

    write_json(normalized_dir(project_id) / "menu_items_fdd.json", model.to_dict())
    md = ["# FDD-Grade Menu Model", "", f"Currency: {model.currency}", ""]
    md.append(f"Evidence label: {model.evidence_label}")
    md.append("")
    md.append("## Items")
    if model.items:
        md.append("| Name | Category | Price | Role | Kasavana | Evidence |")
        md.append("| --- | --- | --- | --- | --- | --- |")
        for it in model.items:
            md.append(
                f"| {it['name']} | {it['category']} | {it['price']} | {it['role']} | "
                f"{it['kasavana_quadrant']} | {it['evidence_label']} |"
            )
    else:
        md.append("_No menu items parsed. Run b2s_extract_menu first._")
    md.append("")
    md.append("## Category price bands")
    for cat, band in model.category_price_bands.items():
        md.append(f"- {cat}: {band}")
    md.append("")
    md.append("## Unknowns")
    for u in model.unknowns:
        md.append(f"- {u}")
    write_text(normalized_dir(project_id) / "menu_items_fdd.md", "\n".join(md))
    return model
