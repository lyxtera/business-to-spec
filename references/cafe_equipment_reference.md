# Cafe Equipment Reference

Generic equipment reference for a smoothie-bowl / breakfast-cafe / coffee concept. The
plugin uses `data/equipment_taxonomy.json` for the canonical list; cost ranges are
ASSUMPTION unless a user provides a quote. All cost figures are LOCAL_REQUIRED to confirm.

## Production

- Commercial blender (high-power, 2+ units for peak)
- Refrigerated prep table / under-counter fridge
- Upright freezer (fruit, frozen banana, ice)
- Granita / soft-serve machine (optional, concept-dependent)
- Microware / toaster (light warming, optional)
- Weights, portion scoops, tamper

## Cold / storage

- Reach-in fridge (toppings, dairy alternatives)
- Freezer (fruit, frozen banana)
- Dry storage shelving
- First-in-first-out labeling system

## Front of house

- POS terminal + peripheral (printer, cash drawer, card reader)
- Display chiller (grab-and-go, optional)
- Coffee machine (if program observed) — espresso, grinder
- Water filtration
- Serving ware, utensils, packaging station

## Utilities / facilities

- 3-phase or adequate single-phase power (LOCAL_REQUIRED)
- Grease trap / drainage (LOCAL_REQUIRED)
- Ventilation / extraction (LOCAL_REQUIRED if cooking)
- Hand-wash and dish-wash sinks (food-safety required)

## Build-out items

- Counters, shelving, seating, lighting, signage, flooring
- CCTV, alarm, fire safety

## Cost model note

The plugin emits equipment as `StartupCostLineItem` entries with low/base/high ranges.
It never asserts a specific brand or proprietary configuration as required; it suggests
capacity (e.g. "2+ high-power blenders for peak") and flags exact specs as LOCAL_REQUIRED.
