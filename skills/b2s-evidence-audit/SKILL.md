---
name: b2s-evidence-audit
description: Claim validation and evidence-quality audit for business-to-spec projects — detects unsupported claims, overconfident inferences, unlabeled numbers, and copying/legal risk in a generated spec. Use after b2s_generate_spec, or when the user asks to audit, validate, or check a spec for accuracy/risk.
---

# B2S Evidence Audit

Run `b2s_validate_claims(project_id)` (or `/b2s audit <project_id>`) after
`b2s_generate_spec`. This should be the last step before calling a project complete —
never hand a spec to the user without running this first.

## What it checks

`analyzers.claim_validator.validate_claims` reads `outputs/spec.md` and scans every
non-header line for:

1. **Unsupported claims** — lines describing hidden operational details (staff, rent,
   supplier, layout, permits) using assertive verbs (is/are/has/have/will) without any
   confidence label (`inferred`, `observed`, `assumption`, `unknown`).
2. **Overconfident claims** — lines marked `[observed]` when the project has zero
   evidence items, or numeric values without a range/assumption label. Markdown headers,
   day-range patterns (e.g. "5-10 days"), and the computed "Evidence coverage: X%" line
   are excluded from this check (they aren't claims about the reference business).
3. **Copying risks** (`detect_copying_risks`) — exact phrase overlap between `spec.md`
   and the stored evidence text, flagged by severity. Any hit means evidence language
   leaked into the spec verbatim and must be rewritten functionally.
4. **Unknowns** — every line marked `[unknown]`, surfaced back to the user as an explicit
   register, not hidden.

If `summarize_evidence(project_id)["evidence_count"] == 0`, the report immediately flags
"Spec generated without evidence items" — this is a hard signal the project needs real
collection before the spec is trustworthy (expected for `quick`-depth projects; not
acceptable for `standard`/`deep`).

## Score

```
score = 100
  - min(40, unsupported_claims * 5)
  - min(30, overconfident_claims * 3)
  - min(30, copying_risks * 5)
```

There's no fixed "pass" threshold — use judgment based on depth mode. A `quick` spec
scoring 60-70 with mostly `assumption`-labeled economics is expected; a `deep` spec
scoring under 80 usually means evidence collection was skipped somewhere.

## Output

`outputs/validation_report.md` with the score and per-category findings. The JSON
result (also returned to the caller) has: `claims_checked`, `unsupported_claims`,
`overconfident_claims`, `copying_risks`, `unknowns`, `score`, `recommendations`.

## After a low score

1. If `unsupported_claims` is high — go back to the relevant analyzer tool and add the
   missing confidence label, or collect the evidence needed to support it (see
   `business-to-spec`'s human-in-the-loop collection pattern).
2. If `copying_risks` is non-empty — rewrite the flagged spec lines to describe the
   item/claim functionally instead of reusing the evidence phrase.
3. If `unknowns` is high — hand off to `b2s-field-validation` to turn them into a
   concrete research plan rather than leaving them open-ended.
4. Re-run `b2s_validate_claims` after fixes to confirm the score improved.
