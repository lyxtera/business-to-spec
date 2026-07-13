# business-to-spec Hermes plugin

Reverse-engineer public physical businesses into non-infringing operating specs.

## Install

Copy or clone this repository into `~/.hermes/plugins/business-to-spec`, then enable it:

```bash
hermes plugins enable business-to-spec
```

For project-local development, set `HERMES_ENABLE_PROJECT_PLUGINS=true` and place the plugin under `.hermes/plugins/`.

## Quick start

```
/b2s spec "Reference Cafe" --type breakfast-cafe --target "Canggu, Bali" --depth standard
```

Or use tools directly:

1. `b2s_init_project`
2. Collect evidence with Hermes web/search tools
3. `b2s_add_evidence` / `b2s_import_web_snapshot`
4. `b2s_extract_menu`, `b2s_mine_reviews`
5. `b2s_build_offer_map`, `b2s_build_service_blueprint`, `b2s_estimate_unit_economics`
6. `b2s_generate_spec`, `b2s_validate_claims`, `b2s_export_project`

## What it produces

```
.business-to-spec/projects/<project-id>/
  project.json
  evidence.jsonl
  normalized/
  analysis/
  outputs/spec.md
  outputs/validation_report.md
  outputs/evidence_report.md
  outputs/field_research_checklist.md
  outputs/opening_roadmap.md
```

## Supported sectors

- Cafe MVP (primary)
- Restaurant
- Retail
- Local service

Load sector skills via `skill_view("business-to-spec:b2s-cafe")` etc.

## Evidence rules

Confidence labels: `observed`, `strongly_inferred`, `weakly_inferred`, `assumption`, `unknown`.

## Non-infringement rules

Do not copy names, logos, trade dress, protected text, recipes, private data, or claim affiliation.

## Optional API providers

Documented in `references/source_adapter_rules.md`. Read at runtime (not gated in plugin.yaml):

- Firecrawl (`FIRECRAWL_API_KEY`)
- Apify (`APIFY_TOKEN`)
- SerpAPI (`SERPAPI_KEY`)
- Google Places (`GOOGLE_PLACES_API_KEY`)
- Yelp Fusion (`YELP_API_KEY`)

Plugin works without paid keys.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Refresh monitoring

Use `/b2s refresh <project_id>` or schedule Hermes automations/cron to re-run evidence collection and diff snapshots.
