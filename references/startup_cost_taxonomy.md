# Startup Cost Taxonomy

Generic line-item taxonomy for modeling initial investment in a physical food/beverage or
retail business. The plugin's `StartupCostLineItem` uses this taxonomy for category and
subcategory; all amounts are LOW / BASE / HIGH ranges (never a single point) unless the
user supplies exact figures.

## Categories

| Category | Typical subcategories |
|---|---|
| Lease & deposit | Security deposit, advance rent, legal/agent fees |
| Design & professional | Architecture, interior design, branding, permits filing |
| Permits & licenses | F&B hygiene, business reg, signage, music, LOCAL_REQUIRED |
| Build-out | Civil, plumbing, electrical, HVAC, flooring, ceilings, paint |
| Kitchen / production equipment | Blenders, ovens, fridges, freezers, prep stations |
| Front-of-house | Counters, seating, POS hardware, signage, decor |
| Opening inventory | Food, beverage, packaging, cleaning supplies |
| Technology systems | POS software, accounting, inventory, loyalty, CCTV |
| Marketing & launch | Soft launch, launch campaign, social, photography |
| Training | Internal labor during training, external trainers |
| Working capital | 1-3 months runway for payroll + rent before break-even |
| Contingency | 5-10% of above (LOCAL_REQUIRED to size) |

## Usage

- Every line item carries an evidence_label and source_ids.
- Items requiring local quotes are flagged `local_validation_required: true`.
- The total investment range is the sum of BASE; LOW/HIGH show variance drivers.
