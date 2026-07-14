# FDD-Grade Gap Check

Run `b2s_gap_check_fdd_grade` after generating a spec. Every check below must pass
(strict mode) before the spec is considered FDD-grade-complete.

## Required checks

1. All required sections exist (see data/fdd_grade_required_sections.json).
2. Every major claim has an evidence label (OBSERVED / INFERRED_STRONG / INFERRED_WEAK / ASSUMPTION / LOCAL_REQUIRED / UNKNOWN).
3. Financial numbers have assumptions or sources (source id, assumption note, or LOCAL_REQUIRED flag).
4. Unknowns are listed explicitly in the unknowns register.
5. Local permits / wages / rent / vendor quotes are marked LOCAL_REQUIRED unless evidenced.
6. No instruction copies brand / trade dress / exact menu language.
7. Startup cost model includes low / base / high ranges or explains why unavailable.
8. Service blueprint includes frontstage and backstage flows.
9. SOP bundle includes: opening, closing, prep, cleaning, inventory, ordering, training, incident, cash/POS closeout.
10. Opening roadmap includes: pre-lease, lease/design, permits, build-out, hiring, training, soft launch, launch, stabilization.

## Output

```
{
  "status": "passed" | "warning" | "failed",
  "missing_sections": [...],
  "unlabeled_claims": [...],
  "hidden_facts_as_known": [...],
  "missing_startup_ranges": bool,
  "missing_sop_items": [...],
  "missing_roadmap_phases": [...],
  "warnings": [...]
}
```
