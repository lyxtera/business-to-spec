# Evidence Labeling Policy

The business-to-spec plugin classifies every major claim with one evidence label. This
policy defines each label, when to use it, and the anti-false-certainty rules that all
analyzers and the spec writer must follow.

## Labels

| Label | Meaning | Example |
|---|---|---|
| OBSERVED | Directly visible in public evidence or user-provided documents | Menu price from a delivery app screenshot |
| INFERRED_STRONG | Strongly supported by multiple independent public signals | High delivery share given 399 delivery-platform ratings |
| INFERRED_WEAK | Plausible but weakly supported by a single or indirect signal | Seat count from a street-view photo |
| ASSUMPTION | Required planning assumption, not a factual claim | Rent modeled as a range because no lease is public |
| LOCAL_REQUIRED | Must be checked locally before relied upon | Permit list, wage rates, build-out quotes |
| UNKNOWN | Cannot be determined from available evidence | Actual net profit margin |

## Anti-false-certainty rules (mandatory)

1. Never present hidden facts as known. Hidden facts include: rent, supplier contracts,
   wage rates, true COGS, exact recipes, lease terms, private manuals, internal SOPs,
   proprietary training, and actual margins.
2. Every numeric model uses ranges or explicitly flagged single values with a source id.
3. LOCAL_REQUIRED items must not be silently converted to assumptions in the final spec.
4. The unknowns register must list every material gap, with why it matters and how to
   validate it.
5. Financial-performance sections are scenario-based and labeled as estimates, never as
   guarantees or representations of the reference business's actual results.

## Mapping to legacy labels

The legacy `Confidence` enum (observed / strongly_inferred / weakly_inferred / assumption /
unknown) maps onto the FDD-grade labels as:

- observed -> OBSERVED
- strongly_inferred -> INFERRED_STRONG
- weakly_inferred -> INFERRED_WEAK
- assumption -> ASSUMPTION
- unknown -> UNKNOWN (with LOCAL_REQUIRED used where local validation is required)

Both label sets coexist; FDD-grade tools prefer the six-value set.
