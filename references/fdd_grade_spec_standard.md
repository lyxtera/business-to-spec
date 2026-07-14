# FDD-Grade Spec Standard

This document defines what a "FDD-grade" (franchise-disclosure-grade) physical-business
operating spec means for the business-to-spec plugin, and why it is structured the way it is.

## Purpose

An FDD-grade spec is an operator-ready document that lets a founder recreate a *similar*
non-infringing business from publicly observable evidence, with every hidden operational
fact explicitly labeled rather than guessed. It is modeled on the *section architecture* of
a franchise disclosure document (FDD) and an operations manual — not on its protected language.

## What "FDD-grade" adds over the standard spec

| Standard spec (20 sections) | FDD-grade spec (29 sections + appendices) |
|---|---|
| Concept + business model | + Site criteria, layout/throughput, equipment/build-out |
| Menu + offer | + Pricing/purchase-trigger model, menu-engineering table |
| Service blueprint (single) | + Separate frontstage + backstage blueprints, SOP bundle |
| Unit economics (ranges) | + Startup cost model (low/base/high), monthly opex model, 4 scenarios |
| Competitive + risks | + Risk register, legal/permit section, opening roadmap, implementation work orders |

## Evidence discipline

Every major claim uses one label:

- **OBSERVED** — directly visible in public evidence or user-provided documents.
- **INFERRED_STRONG** — strongly supported by multiple public signals.
- **INFERRED_WEAK** — plausible but weakly supported.
- **ASSUMPTION** — required planning assumption, not a factual claim.
- **LOCAL_REQUIRED** — must be checked locally: permits, rents, wages, vendors, build-out quotes.
- **UNKNOWN** — cannot be determined from available evidence.

Hidden facts (rent, wages, supplier contracts, true COGS, exact recipes, lease terms,
private manuals, internal SOPs, proprietary training, actual margins) must NEVER be stated
as known. They are labeled ASSUMPTION, LOCAL_REQUIRED, or UNKNOWN.

## Acceptance bar

A generated FDD-grade spec is acceptable when:

1. All 29 top-level sections exist.
2. All 10 appendices exist.
3. Every financial number carries a source id, assumption note, or LOCAL_REQUIRED flag.
4. The startup cost model has low/base/high ranges (or explains why unavailable).
5. A non-infringement section and field-validation checklist are present.
6. No instruction copies brand, trade dress, exact recipes, or proprietary manuals.

See `data/fdd_grade_required_sections.json` for the machine-readable checklist used by
`b2s_gap_check_fdd_grade`.
