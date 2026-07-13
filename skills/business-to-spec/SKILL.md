---
name: business-to-spec
description: Reverse-engineer a public physical business (cafe, restaurant, retail store, or local service) into a non-infringing operating specification with evidence-backed ranges. Use when the user asks to recreate, clone, benchmark against, or "spec out" a real-world business, or mentions business-to-spec / b2s.
---

# Business-to-Spec Orchestrator

Turns public research about a reference physical business into `outputs/spec.md`: a
confidence-labeled operating spec (offer, service model, unit economics, staffing) that
never copies protected content. This is the entry-point skill; it loads a sector pack
(`b2s-cafe` / `b2s-restaurant` / `b2s-retail` / `b2s-local-service`) for sector-specific depth.

## Core rules

1. **Physical businesses only.** If the target is pure software/SaaS, say this skill isn't optimized for it.
2. **Never fabricate hidden facts.** Every claim about the reference business carries one of five labels: `observed`, `strongly_inferred`, `weakly_inferred`, `assumption`, `unknown`. Prefer ranges over point estimates.
3. **Never copy protected content.** Do not paste verbatim menu text, brand names, logos, taglines, or trade dress into `spec.md` — describe them functionally instead (e.g. "a signature espresso-based breakfast drink" not the actual drink name).
4. **Human-in-the-loop is the default collection path, not a fallback.** This plugin's tools never fetch the web themselves. For every evidence source:
   - First try Hermes web/search/browser tools (or a configured paid adapter — Firecrawl, Apify, SerpAPI, Google Places, Yelp Fusion — via `b2s_import_web_snapshot`'s `adapter` param) to fetch it automatically.
   - If that isn't possible, times out, or the adapter isn't configured, **ask the user the specific question** for that source category (see step 3 below) rather than silently skipping it or inventing an answer.
   - Store whatever comes back — Hermes-fetched, adapter-fetched, or user-supplied — with `b2s_add_evidence` / `b2s_import_web_snapshot`.

## Workflow

1. **Init**: `b2s_init_project` with `reference_business`, `business_type` (e.g. `breakfast-cafe`, `restaurant`, `retail`, `local-service`), `reference_location`, `target_location`, `depth` (`quick`|`standard`|`deep`). Returns `project_id` and `next_steps`.
2. **Load the sector pack** matching the detected sector: `business-to-spec:b2s-cafe`, `b2s-restaurant`, `b2s-retail`, or `b2s-local-service`. Sector is auto-detected from `business_type` (see `analyzers/sector.py`); when unsure, `retail`/`local_service` keywords like "boutique", "store", "booking", "service" resolve deterministically.
3. **Collect evidence** (human-in-the-loop first, per rule 4). Run `/b2s collect <project_id> --sources website,menu,reviews,maps,competitors,jobs` for the exact question to ask per category, or call each in order:
   - `b2s_import_web_snapshot` (website, menu, jobs, press, social pages) — pass `url` + optional `adapter` if a paid adapter is configured, or paste `html_or_text` directly from the user/browser tool.
   - `b2s_add_evidence` with `source_type` in `WEBSITE|MENU|MAPS|REVIEW|SOCIAL|PHOTO|JOB|PRESS|PERMIT|COMPETITOR|USER|INFERRED` for anything not fetched via a URL (e.g. a maps listing the user described, review text pasted in).
4. **Extract structured data**:
   - `b2s_extract_menu` (menu/retail catalog items — routes to product-catalog extraction automatically for `retail` sector)
   - `b2s_mine_reviews` with a `reviews` array (`source`, `rating`, `date`, `text`, `url` per review)
   - `b2s_build_competitor_matrix` with a `competitors` array
5. **Analyze**:
   - `b2s_build_offer_map`, `b2s_build_service_blueprint`, `b2s_estimate_unit_economics`
6. **Generate and validate**:
   - `b2s_generate_spec` (template auto-matches sector unless overridden)
   - `b2s_validate_claims` — always run before calling the project done
   - `b2s_export_project` — writes `spec.md`, `evidence.jsonl`, `validation_report.md`, `field_research_checklist.md`
7. Report the project paths, evidence coverage %, and validation score back to the user concisely.

## Depth modes

| Depth | What happens | Spec character |
|---|---|---|
| `quick` | `/b2s quick` runs the full loop immediately (offer map + unit economics + spec) with **no evidence collection step** | Fast, assumption-heavy — every economic figure is a sector-default range, not evidence-derived |
| `standard` | `/b2s spec --depth standard` requires real evidence first: website/menu/maps/reviews → offer map → service blueprint → economics → spec → validate | Evidence-grounded, moderate confidence |
| `deep` | standard + assumption map (`b2s_field-plan`) + field research checklist + jobs/permits/supplier signals | Most thorough, still explicit about unknowns |

## Slash commands

- `/b2s start "Reference Business" --type breakfast-cafe --reference-location "City" --target-location "City" --depth standard` — init only, no loop run
- `/b2s quick "Reference Business" --type cafe --location "City"` — init + immediately runs the quick loop and generates a spec
- `/b2s spec "Reference Business" --type cafe --target "City" --depth standard` — init + returns the concrete next-step loop for standard/deep (evidence collection can't run synchronously from a slash command)
- `/b2s collect <project_id> --sources website,menu,reviews` — human-in-the-loop collection checklist with the exact question per source
- `/b2s audit <project_id>` — runs `b2s_validate_claims`
- `/b2s refresh <project_id>` — diffs new evidence against the last snapshot for material changes (see `b2s-refresh-monitor`)
- `/b2s field-plan <project_id>` — writes the field-research checklist (see `b2s-field-validation`)

## Worked example

```
User: Reverse-engineer "Sisterfields" in Seminyak as a template for a similar cafe in Canggu.

1. b2s_init_project(reference_business="Sisterfields", business_type="breakfast-cafe",
   reference_location="Seminyak, Bali", target_location="Canggu, Bali", depth="standard")
   -> project_id: sisterfields-cafe-seminyak-canggu-bali

2. Load business-to-spec:b2s-cafe sector pack.

3. Try Hermes browser tool on the official website and Google Maps listing.
   If the browser tool can't render the menu page, ask the user:
   "Can you open the menu or order page and paste the item names, descriptions,
   and prices exactly as listed, category by category?"
   -> paste result via b2s_import_web_snapshot(source_hint="menu", html_or_text=...)

4. b2s_extract_menu(project_id=..., source_evidence_ids=[...])
5. b2s_mine_reviews(project_id=..., reviews=[...])
6. b2s_build_competitor_matrix(project_id=..., competitors=[...], target_location="Canggu, Bali")
7. b2s_build_offer_map / b2s_build_service_blueprint / b2s_estimate_unit_economics
8. b2s_generate_spec(project_id=...) -> outputs/spec.md
9. b2s_validate_claims(project_id=...) -> score, unsupported/overconfident claims
10. b2s_export_project(project_id=...) -> full export pack
```

## Related skills

- Sector depth: `b2s-cafe`, `b2s-restaurant`, `b2s-retail`, `b2s-local-service`
- `b2s-evidence-audit` — claim validation deep-dive
- `b2s-refresh-monitor` — keeping a completed spec current
- `b2s-field-validation` — turning unknowns into an in-person research plan
