"""Retail product-category / SKU architecture extraction.

Retail storefronts don't have a "menu" - they have a merchandising
architecture of product categories, price bands, and basket roles. This
reuses the generic line/price parsing engine from menu_engineering.py but
replaces the cafe/restaurant category+role model with a retail one (product
category, basket role, and markup-based margin instead of food-cost %).
"""

from __future__ import annotations

from typing import Any

from ..models import Confidence, MenuItem
from .menu_engineering import CATEGORY_HEADER, ITEM_LINE, parse_price

RETAIL_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "apparel": ("shirt", "dress", "jacket", "jeans", "t-shirt", "sweater", "clothing"),
    "footwear": ("shoes", "sandals", "boots", "sneakers"),
    "accessories": ("bag", "wallet", "belt", "jewelry", "sunglasses", "hat", "scarf"),
    "beauty": ("skincare", "makeup", "cosmetics", "perfume", "shampoo"),
    "home_goods": ("candle", "decor", "furniture", "kitchenware", "homeware"),
    "food_and_beverage_retail": ("coffee beans", "tea", "snack", "chocolate", "wine", "beer"),
    "electronics": ("headphones", "charger", "speaker", "gadget"),
    "gifts_and_stationery": ("card", "notebook", "gift", "stationery"),
}

# Retail margin is a markup on wholesale cost, not a food-cost %. Ranges are
# expressed the same way as MenuItem.estimated_contribution_margin_range for
# schema compatibility (gross margin fraction of retail price).
BASKET_ROLE_MARGIN: dict[str, list[float]] = {
    "anchor": [0.35, 0.50],
    "margin_driver": [0.55, 0.75],
    "impulse_addon": [0.45, 0.65],
    "traffic_driver": [0.20, 0.40],
}


def detect_retail_category(name: str, header: str = "") -> str:
    text = f"{header} {name}".lower()
    for category, keywords in RETAIL_CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return category
    if header:
        return header.lower().replace(" ", "_").strip("_") or "general_merchandise"
    return "general_merchandise"


def infer_basket_role(category: str, price: float, position_index: int) -> str:
    if category in {"food_and_beverage_retail", "gifts_and_stationery"} and 0 < price < 100000:
        return "impulse_addon"
    if position_index == 0:
        return "anchor"
    if category in {"apparel", "footwear", "home_goods", "beauty"}:
        return "margin_driver"
    return "traffic_driver"


def extract_product_catalog(
    text: str,
    *,
    currency_hint: str = "",
    source_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Extract a retail product-category architecture from plain text (a
    product list, pasted catalog page, or price list)."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    current_header = ""
    items: list[MenuItem] = []
    uncertainties: list[str] = []

    for idx, line in enumerate(lines):
        header_match = CATEGORY_HEADER.match(line)
        if header_match and not ITEM_LINE.match(line):
            current_header = header_match.group(1).strip()
            continue

        price, currency = parse_price(line, currency_hint)
        name = line
        item_match = ITEM_LINE.match(line)
        if item_match:
            name = item_match.group(1).strip(" .-\u2013\u2014")
        elif price <= 0:
            if len(line) > 80 or line.count(" ") > 12:
                continue
            name = line.strip(" .-\u2013\u2014")

        if len(name) < 3:
            continue

        category = detect_retail_category(name, current_header)
        role = infer_basket_role(category, price, idx)
        margin_range = BASKET_ROLE_MARGIN.get(role, [0.35, 0.55])

        items.append(
            MenuItem(
                name=name,
                category=category,
                price=price,
                currency=currency,
                source_ids=list(source_ids or []),
                estimated_food_cost_pct_range=[round(1 - margin_range[1], 2), round(1 - margin_range[0], 2)],
                estimated_contribution_margin_range=margin_range,
                role=role,
                confidence=Confidence.STRONGLY_INFERRED.value if price > 0 else Confidence.WEAKLY_INFERRED.value,
            )
        )

    if not items:
        uncertainties.append("No retail products could be parsed from the provided text.")

    prices = [i.price for i in items if i.price > 0]
    price_bands: dict[str, list[float]] = {}
    if prices:
        for category in sorted({i.category for i in items}):
            cat_prices = [i.price for i in items if i.category == category and i.price > 0]
            if cat_prices:
                price_bands[category] = [min(cat_prices), max(cat_prices)]
        price_bands["overall"] = [min(prices), max(prices)]

    anchors = [i.name for i in items if i.role == "anchor"]
    return {
        "items": items,
        "categories": sorted({i.category for i in items}),
        "price_bands": price_bands,
        "hero_items": anchors[:3] or [i.name for i in items[:3]],
        "addon_signals": [i.name for i in items if i.role == "impulse_addon"][:5],
        "bundle_signals": [],
        "uncertainties": uncertainties,
        "business_type": "retail",
        # Basket size is a store-level assumption, not derivable from a
        # product list alone; always an assumption pending field validation.
        "estimated_basket_size_range": [2, 4],
        "basket_size_confidence": Confidence.ASSUMPTION.value,
    }
