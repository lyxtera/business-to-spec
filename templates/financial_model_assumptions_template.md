# Financial Model Assumptions

Document every assumption behind the unit-economics and startup-cost models. Each row is
traceable to a source id or flagged LOCAL_REQUIRED.

| Assumption | Value / range | Basis | Evidence label | Source id |
|---|---|---|---|---|
| Average ticket | 60k-150k IDR | Menu prices observed | OBSERVED / INFERRED_STRONG | ev-menu |
| Daily covers | 60-200 | Rating volume +同类 benchmark | INFERRED_STRONG | ev-ratings |
| Food COGS % | 26-40% | Bali ingredient benchmarks | ASSUMPTION | |
| Labor % | 22-35% | Staffing model | ASSUMPTION | |
| Rent / month | 15M-30M IDR | Similar Ubud locations | LOCAL_REQUIRED | |
| Delivery commission % | 20-30% | Platform standard | ASSUMPTION | |
| Contribution margin % | 30-45% | Revenue - variable | ASSUMPTION | |
| Break-even covers/day | derived | fixed / CM | derived | |

Rules:
- No single-point pseudo-precision unless the user supplied exact data.
- LOCAL_REQUIRED rows must be quoted before the model is treated as validated.
- Financials are estimates, not a representation of the reference's actual results.
