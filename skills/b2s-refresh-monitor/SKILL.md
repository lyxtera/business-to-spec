---
name: b2s-refresh-monitor
description: Scheduled or on-demand monitoring loop that re-checks a business-to-spec project's reference business for material changes (menu prices, review complaints, new competitors, hiring signals) and diffs them against the last snapshot. Use when the user asks to keep a spec current, check for changes, or refresh a project.
---

# B2S Refresh Monitor

`refresh.py` snapshots the observable state of a project every time `/b2s refresh
<project_id>` runs, diffs it against the previous snapshot, and appends the result to
`change_log.jsonl`. The first run for a project has no prior snapshot, so it always
reports "no material changes" — it's establishing the baseline.

## Workflow

1. Re-check the sources most likely to drift: website, menu/price page, reviews, maps
   listing, competitor set, job boards. Try Hermes web/search tools first; if a source
   can't be fetched automatically, ask the user the same human-in-the-loop question used
   during initial collection (see `business-to-spec` skill / `/b2s collect`).
2. Store any new content with `b2s_add_evidence` / `b2s_import_web_snapshot`. If prices
   changed, re-run `b2s_extract_menu` so `normalized/menu_items.json` reflects the new
   prices before refreshing.
3. Run `/b2s refresh <project_id>`. This calls `refresh.refresh_project`, which:
   - Snapshots `menu_prices` (name → price from `normalized/menu_items.json`),
     `review_complaints` (theme → count from `normalized/reviews.json`), `competitors`
     (name list from `normalized/competitors.json`), and `job_signals` (evidence items
     with `source_type=JOB`), plus evidence count/source-type set and coverage %.
   - Diffs against the prior snapshot saved in `refresh_manifest.json`.
   - Appends one JSON line to `change_log.jsonl` with the full diff.
4. If `has_material_changes` is true, decide whether to regenerate: re-run
   `b2s_generate_spec` + `b2s_validate_claims` if the change affects a spec section
   (e.g. a >10% price move should update the unit-economics narrative).

## Material change types (`MATERIAL_THRESHOLDS`)

| Type | Trigger | Threshold |
|---|---|---|
| `menu_price_change` | Any menu item's price moved (either direction) vs. the prior snapshot | ≥10% (`menu_price_change_pct`) |
| `review_complaint_spike` | A review complaint theme's count increased | ≥3 more mentions (`review_complaint_spike`) |
| `new_competitor_entrant` | A competitor name appears in the current snapshot that wasn't in the prior one | any |
| `new_hiring_signal` | A new `JOB`-type evidence item (role/title) appears that wasn't seen before | any |
| `new_source_category` | A `source_type` appears that wasn't present before (e.g. first `SOCIAL` evidence added) | any |
| `evidence_added` | Evidence count increased | any (always material if ≥1 new item) |
| `coverage_change` | Evidence coverage % moved | ≥5 percentage points |

Each material change in the result includes concrete `detail` (e.g. per-item price
before/after and `pct_change` for `menu_price_change`; theme before/after/delta for
`review_complaint_spike`) — report the specifics to the user, not just the change type.

## Scheduling

Use a Cursor Automation (see the `automate` skill) or cron-like loop skill to run
`/b2s refresh <project_id>` on an interval (e.g. weekly for menu/competitor drift). Always
gate the re-fetch step on the same human-in-the-loop pattern as initial collection — an
automation should ask the user for anything it can't fetch itself rather than silently
skipping that source on every run.
