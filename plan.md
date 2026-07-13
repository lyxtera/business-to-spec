# plan.md - Hermes plugin: Business-to-Spec

## 0. Objective

Build a Hermes plugin named `business-to-spec` that reverse-engineers a public, physical, non-software reference business into a recreateable but non-infringing operating specification.

Primary example: breakfast cafe.

General target categories:

- Cafe / breakfast cafe / coffee shop
- Restaurant / QSR / fast casual / bakery
- Retail storefront
- Local service business
- Wellness / fitness / hospitality-lite concepts
- Other brick-and-mortar or physical operations where the public surface can be observed

Primary user request:

> Provide a reference business model, URL, name, place, or idea, then generate a spec to recreate a similar business without copying protected assets.

The plugin must provide:

1. Hermes-native plugin tools.
2. Bundled Hermes/Agent Skills.
3. Agentic loops for end-to-end research, extraction, synthesis, validation, and refresh.
4. Evidence-grounded outputs with observed/inferred/unknown labels.
5. Reusable sector packs, starting with cafe/restaurant.

Non-goal: clone a business by copying branding, trade dress, proprietary recipes, source material, confidential data, or protected creative expression.

---

## 1. Research conclusion

No exact public skill was found for physical `reference business -> recreateable operating spec`.

The closest useful pieces are scattered across these categories:

1. SaaS reverse engineering skills - useful architecture, wrong domain.
2. Restaurant audit and menu engineering skills - useful sector modules.
3. Restaurant operations diagnostics - useful prime cost, labor, and COGS logic.
4. Local SEO skills - useful local discovery, persistent briefs, scheduled monitoring, and local data-layer pattern.
5. Business Model Canvas / startup planning skills - useful high-level business model structure.
6. Unit economics skills - useful profitability model, but must be adapted from SaaS/e-commerce to physical throughput economics.
7. Data extraction skills - useful source adapter pattern for Google Maps, menus, reviews, social, and hospitality platforms.
8. Hermes plugin docs - define exact plugin structure, tool registration, bundled skills, hooks, slash commands, and context injection.
9. Agent Skills spec - define standard `SKILL.md` folder structure and progressive disclosure model.

Important design conclusion:

Do not adapt `saas-reverse` directly. Keep only its high-level pipeline:

```text
reference target -> public surface collection -> evidence extraction -> model decomposition -> reconstruction blueprint -> implementation prompt/spec
```

Replace its SaaS concepts as follows:

```text
features -> offer/service components
pricing tiers -> menu/service economics
tech stack -> operating stack
user flows -> service blueprint
app data model -> inventory/recipe/labor/location model
build complexity -> opening complexity
churn vectors -> complaint/repeat-visit vectors
coding prompt -> opening and operating playbook
```

---

## 2. Source pieces to cherry-pick

### 2.1 SaaS Reverse (`veyralabsgroup/saas-reverse`)

Source: https://github.com/veyralabsgroup/saas-reverse

Cherry-pick:

- Domain/reference intake pattern.
- Multi-source scrape/research pipeline.
- Explicit output taxonomy: product reality, feature map, business model, moat, churn, complexity, prompt.
- Evidence-to-blueprint conversion.
- Confidence separation between observed and inferred signals.

Reject or replace:

- SaaS pricing pages.
- Tech stack detection.
- User onboarding/product feature focus.
- Software implementation prompt.

Physical equivalent:

- Public business surface scan.
- Offer map.
- Menu/service economics.
- Operating stack.
- Service blueprint.
- Location model.
- Opening roadmap.

### 2.2 AI Restaurant Team / Restaurant Skills

Sources:

- https://github.com/findiacs/ai-restaurant-skills
- https://github.com/zubair-trabzada/ai-restaurant-claude
- https://github.com/miron-tech/restaurant-claude-skills

Cherry-pick:

- Restaurant orchestrator with subagents.
- Commands for audit, reviews, menu, pricing, online presence, social, competitors.
- 5-agent audit split: reviews, menu, presence, marketing, competition.
- Restaurant type detection: QSR, casual, fine dining, cafe, pizza, ethnic, bar.
- Menu engineering flow.
- Review sentiment and complaint extraction.
- Local competitor comparison.

Modify:

- Current orientation is marketing/optimization for an existing owner.
- Our orientation is reconstruction/specification for a new operator.
- Add hidden-operations uncertainty labels.
- Add equipment, site, staffing, suppliers, permits, fit-out, and launch plan.

### 2.3 Restaurant Menu Engineering

Sources:

- https://github.com/findiacs/ai-restaurant-skills/blob/main/skills/restaurant-menu/SKILL.md
- https://thefenneclab.com/restaurant-operations/menu-engineering-calculator/
- https://restaurantmargin.com/menu-engineering

Cherry-pick:

- Menu item cataloging.
- Category, name, description, price, photo, position, descriptors.
- Contribution margin estimation.
- Popularity estimation from reviews/photos/menu position.
- Kasavana matrix: Star, Plowhorse, Puzzle, Dog.
- Pricing psychology and combo/add-on opportunities.

Modify:

- Use conservative ranges, not fake precision.
- For a reference business, infer likely margin drivers and purchase triggers.
- For a recreation spec, generate a reference menu architecture, not exact copy.

### 2.4 Restaurant Ops Analyzer

Source: https://github.com/Sayemnyc/claude-skills-toolkit/blob/main/skills/restaurant-ops-analyzer/SKILL.md

Cherry-pick:

- Prime cost framing.
- COGS + labor cost as core operator metric.
- Labor-per-shift math.
- COGS variance logic.
- Focus on one operational leak at a time.
- Operator language rather than generic business language.

Modify:

- Original skill diagnoses data supplied by an owner.
- Our plugin must create an estimated economic model from public evidence plus assumptions.
- Always label assumptions and ranges.

### 2.5 Local SEO Skills

Source: https://github.com/garrettjsmith/localseoskills

Cherry-pick:

- Persistent briefs per client/location.
- Scheduled tasks for monitoring and refresh.
- Local data layer with reviews, citations, SERP, GBP, competitors, geogrid.
- Workflow: mention business -> initialize brief -> call data tools -> update brief -> scheduled tasks keep it current.
- Local business orientation instead of generic web research.

Modify:

- Replace SEO deliverables with business reconstruction deliverables.
- Add trade-area, footfall proxies, competitor density, customer occasion, and operating constraints.

### 2.6 Business Model Canvas Skill

Source: https://github.com/RogCP/claude-skill-business-model-canvas

Cherry-pick:

- Existing-company research mode.
- The 9 BMC blocks: customer segments, value propositions, channels, relationships, revenue, key resources, key activities, key partners, cost structure.
- Visual summary output optional.

Modify:

- BMC is too thin as final output.
- Use as a strategy snapshot, not as the spec.
- Add physical operating layers: site, layout, staffing, vendors, equipment, service blueprint, permits, unit economics.

### 2.7 Startup Strategy and Competitive Intelligence Skills

Sources:

- https://github.com/ferdinandobons/startup-skill
- https://github.com/bwerneckm/startup-skills
- https://github.com/lucasgaravelli/pm-skills-claude-code

Cherry-pick:

- Competitor battle cards.
- Pricing landscape.
- Positioning analysis.
- Customer discovery and validation experiment gates.
- Lean Canvas / assumption mapping.
- PRD/roadmap style output discipline.

Modify:

- These are mostly startup/product oriented.
- Physical business spec needs service, location, equipment, staffing, and operating economics.

### 2.8 Financial Unit Economics Skills

Source: https://github.com/StanleyXie/claude-skill-collection/blob/main/skills/financial-unit-economics/SKILL.md

Cherry-pick:

- Unit-level profitability thinking.
- Contribution margin.
- CAC and channel economics where relevant.
- Payback and break-even logic.
- Scenario analysis.

Modify:

- For cafes/restaurants, primary units are order, cover, seat-hour, labor-hour, square-foot-hour, menu category, and location daypart.
- Use restaurant-specific formulas: average ticket, COGS, labor, rent, throughput, seat turns, delivery platform fee, waste, break-even daily sales.

### 2.9 Apify Data Extraction Expert

Source: https://github.com/samehjarour/claude-skills

Cherry-pick:

- Actor/source selection guidance.
- Structured extraction from Google Maps, Google Search, Instagram, TikTok, YouTube, Booking, TripAdvisor, etc.
- Business intelligence extraction workflows.
- Quality checks and compliance framing.

Modify:

- Make Apify optional.
- Use adapters so users can run with Hermes built-in web tools, Firecrawl, Apify, SerpAPI, Google Places API, Yelp Fusion, LocalSEOData MCP, or manual pasted evidence.

### 2.10 Business Assumption Testing / DVF

Source: https://github.com/David-Precoil/testing-business-ideas-with-claude

Cherry-pick:

- Extract -> Map -> Test loop.
- Desirability / Viability / Feasibility separation.
- Assumption language.
- Riskiest-assumption detection.

Modify:

- Use after reconstruction to produce a field-validation checklist.
- Example cafe assumptions:
  - Desirability: local customers will choose this breakfast occasion often enough.
  - Viability: average ticket and gross margin support rent/labor.
  - Feasibility: staff can execute peak morning throughput consistently.

### 2.11 Hermes Plugin and Skills System

Sources:

- https://hermes-agent.nousresearch.com/docs/developer-guide/plugins
- https://hermes-agent.nousresearch.com/docs/user-guide/features/plugins/
- https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/skills.md
- https://github.com/nousresearch/hermes-agent

Requirements to follow:

- Plugin directory under `~/.hermes/plugins/<name>/`.
- `plugin.yaml` manifest.
- `__init__.py` with `register(ctx)`.
- `schemas.py` with model-visible JSON schemas.
- `tools.py` with handlers.
- Handlers accept `args: dict, **kwargs` and always return JSON strings.
- Register tools with `ctx.register_tool(...)`.
- Register bundled skills from `skills/<skill-name>/SKILL.md` with `ctx.register_skill(...)`.
- Register hooks such as `pre_llm_call` for context injection and `post_tool_call` for audit logging.
- Optionally register slash commands via `ctx.register_command(...)`.
- Skills can be loaded by slash command and can be bundled.

---

## 3. Product definition

### 3.1 Plugin name

Canonical name:

```text
business-to-spec
```

Short command alias:

```text
/b2s
```

Full command alias:

```text
/business-to-spec
```

### 3.2 Core promise

Given a reference physical business, produce:

1. Evidence pack.
2. Business model decomposition.
3. Offer/menu/service architecture.
4. Customer journey and service blueprint.
5. Physical operating stack.
6. Location and site criteria.
7. Staffing model.
8. Supplier/inventory model.
9. Unit economics and break-even assumptions.
10. Competitive landscape.
11. Differentiation plan.
12. Opening roadmap.
13. Unknowns and field-validation plan.
14. Non-infringement guardrails.

### 3.3 Example command

```text
/b2s spec "Sisterfields Cafe Seminyak" --type breakfast-cafe --target "Canggu, Bali" --depth deep
```

Expected output folder:

```text
.business-to-spec/projects/sisterfields-cafe-seminyak-canggu/
  project.json
  evidence.jsonl
  normalized/
    business_profile.json
    offer_map.json
    menu_items.json
    reviews.json
    competitors.json
    social_signals.json
    job_signals.json
  analysis/
    bmc.md
    offer_architecture.md
    service_blueprint.md
    operating_stack.md
    unit_economics.md
    location_model.md
    competitor_matrix.md
    assumption_map.md
  outputs/
    spec.md
    validation_report.md
    opening_roadmap.md
    field_research_checklist.md
```

---

## 4. Hermes plugin architecture

### 4.1 Directory structure

Implement this structure:

```text
business-to-spec/
  plugin.yaml
  __init__.py
  schemas.py
  tools.py
  config.py
  storage.py
  models.py
  validators.py
  evidence.py
  orchestrator.py
  adapters/
    __init__.py
    base.py
    web.py
    maps.py
    reviews.py
    menus.py
    social.py
    jobs.py
    costs.py
  analyzers/
    __init__.py
    business_profile.py
    offer_map.py
    menu_engineering.py
    review_mining.py
    competitor_mapping.py
    location_model.py
    operating_stack.py
    service_blueprint.py
    unit_economics.py
    assumption_mapping.py
    spec_writer.py
    claim_validator.py
  skills/
    business-to-spec/
      SKILL.md
    b2s-cafe/
      SKILL.md
    b2s-restaurant/
      SKILL.md
    b2s-retail/
      SKILL.md
    b2s-local-service/
      SKILL.md
    b2s-evidence-audit/
      SKILL.md
    b2s-field-validation/
      SKILL.md
    b2s-refresh-monitor/
      SKILL.md
  references/
    business_to_spec_framework.md
    cafe_operating_model.md
    restaurant_unit_economics.md
    service_blueprint_reference.md
    evidence_confidence_rules.md
    non_infringement_guardrails.md
    source_adapter_rules.md
  templates/
    spec_template.md
    cafe_spec_template.md
    evidence_report_template.md
    validation_report_template.md
    field_research_checklist_template.md
    opening_roadmap_template.md
    restaurant_spec_template.md
    retail_spec_template.md
    local_service_spec_template.md
  data/
    default_cost_ranges.json
    sector_taxonomy.json
    equipment_taxonomy.json
    service_model_taxonomy.json
    permit_checklist_seed.json
  tests/
    test_storage.py
    test_evidence.py
    test_menu_extraction.py
    test_review_mining.py
    test_unit_economics.py
    test_claim_validator.py
    fixtures/
      cafe_menu_text.txt
      cafe_reviews.json
      cafe_business_profile.json
```

### 4.2 `plugin.yaml`

```yaml
name: business-to-spec
version: 0.1.0
description: Reverse-engineer physical businesses into non-infringing operating specs.
author: local
provides_tools:
  - b2s_init_project
  - b2s_add_evidence
  - b2s_import_web_snapshot
  - b2s_extract_menu
  - b2s_mine_reviews
  - b2s_build_competitor_matrix
  - b2s_build_offer_map
  - b2s_build_service_blueprint
  - b2s_estimate_unit_economics
  - b2s_generate_spec
  - b2s_validate_claims
  - b2s_export_project
provides_hooks:
  - pre_llm_call
  - post_tool_call
optional_env:
  - name: BUSINESS_TO_SPEC_DATA_DIR
    description: Override data directory for business-to-spec projects
    secret: false
  - name: FIRECRAWL_API_KEY
    description: Optional web extraction provider
    secret: true
  - name: APIFY_TOKEN
    description: Optional Apify extraction provider
    secret: true
  - name: SERPAPI_KEY
    description: Optional search/local result provider
    secret: true
  - name: GOOGLE_PLACES_API_KEY
    description: Optional Google Places provider
    secret: true
  - name: YELP_API_KEY
    description: Optional Yelp Fusion provider
    secret: true
```

### 4.3 `__init__.py`

Implement registration as follows:

```python
from pathlib import Path
from . import schemas, tools


def register(ctx):
    ctx.register_tool(
        name="b2s_init_project",
        toolset="business_to_spec",
        schema=schemas.B2S_INIT_PROJECT,
        handler=tools.init_project,
    )
    ctx.register_tool(
        name="b2s_add_evidence",
        toolset="business_to_spec",
        schema=schemas.B2S_ADD_EVIDENCE,
        handler=tools.add_evidence,
    )
    ctx.register_tool(
        name="b2s_import_web_snapshot",
        toolset="business_to_spec",
        schema=schemas.B2S_IMPORT_WEB_SNAPSHOT,
        handler=tools.import_web_snapshot,
    )
    ctx.register_tool(
        name="b2s_extract_menu",
        toolset="business_to_spec",
        schema=schemas.B2S_EXTRACT_MENU,
        handler=tools.extract_menu,
    )
    ctx.register_tool(
        name="b2s_mine_reviews",
        toolset="business_to_spec",
        schema=schemas.B2S_MINE_REVIEWS,
        handler=tools.mine_reviews,
    )
    ctx.register_tool(
        name="b2s_build_competitor_matrix",
        toolset="business_to_spec",
        schema=schemas.B2S_BUILD_COMPETITOR_MATRIX,
        handler=tools.build_competitor_matrix,
    )
    ctx.register_tool(
        name="b2s_build_offer_map",
        toolset="business_to_spec",
        schema=schemas.B2S_BUILD_OFFER_MAP,
        handler=tools.build_offer_map,
    )
    ctx.register_tool(
        name="b2s_build_service_blueprint",
        toolset="business_to_spec",
        schema=schemas.B2S_BUILD_SERVICE_BLUEPRINT,
        handler=tools.build_service_blueprint,
    )
    ctx.register_tool(
        name="b2s_estimate_unit_economics",
        toolset="business_to_spec",
        schema=schemas.B2S_ESTIMATE_UNIT_ECONOMICS,
        handler=tools.estimate_unit_economics,
    )
    ctx.register_tool(
        name="b2s_generate_spec",
        toolset="business_to_spec",
        schema=schemas.B2S_GENERATE_SPEC,
        handler=tools.generate_spec,
    )
    ctx.register_tool(
        name="b2s_validate_claims",
        toolset="business_to_spec",
        schema=schemas.B2S_VALIDATE_CLAIMS,
        handler=tools.validate_claims,
    )
    ctx.register_tool(
        name="b2s_export_project",
        toolset="business_to_spec",
        schema=schemas.B2S_EXPORT_PROJECT,
        handler=tools.export_project,
    )

    ctx.register_hook("pre_llm_call", tools.inject_active_project_context)
    ctx.register_hook("post_tool_call", tools.audit_tool_call)

    ctx.register_command("b2s", tools.handle_b2s_command)
    ctx.register_command("business-to-spec", tools.handle_b2s_command)

    skills_dir = Path(__file__).parent / "skills"
    for child in sorted(skills_dir.iterdir()):
        skill_md = child / "SKILL.md"
        if child.is_dir() and skill_md.exists():
            ctx.register_skill(child.name, skill_md)
```

Adjust the command handler signature to match the current Hermes API if needed. The registration pattern and handler rules must follow Hermes docs.

---

## 5. Data model

Use JSONL for evidence and JSON/Markdown for outputs. Do not require a database in MVP. Add SQLite in V1 if needed.

### 5.1 Project

```json
{
  "project_id": "sisterfields-cafe-seminyak-canggu",
  "reference_business": "Sisterfields Cafe Seminyak",
  "reference_urls": [],
  "business_type": "breakfast-cafe",
  "reference_location": "Seminyak, Bali",
  "target_location": "Canggu, Bali",
  "created_at": "2026-07-13T00:00:00Z",
  "updated_at": "2026-07-13T00:00:00Z",
  "status": "collecting",
  "depth": "deep",
  "active": true
}
```

### 5.2 Evidence item

```json
{
  "id": "ev_000001",
  "project_id": "sisterfields-cafe-seminyak-canggu",
  "source_type": "MENU|WEBSITE|MAPS|REVIEW|SOCIAL|PHOTO|JOB|PRESS|PERMIT|COMPETITOR|USER|INFERRED",
  "source_name": "Google Maps",
  "url": "https://...",
  "title": "Menu page",
  "captured_at": "2026-07-13T00:00:00Z",
  "raw_text": "...",
  "raw_json": {},
  "extracted_facts": [
    {
      "fact_id": "fact_000001",
      "claim": "The reference cafe offers all-day breakfast and espresso drinks.",
      "field": "offer_architecture",
      "evidence_quote": "...",
      "confidence": "observed",
      "confidence_score": 0.95
    }
  ],
  "license_notes": "public page snapshot; do not copy text verbatim into final spec"
}
```

### 5.3 Claim confidence enum

Use exactly these labels:

```text
observed
strongly_inferred
weakly_inferred
assumption
unknown
```

Rules:

- `observed`: directly supported by evidence.
- `strongly_inferred`: multiple public signals support it, but not directly stated.
- `weakly_inferred`: plausible from sector norms or partial evidence.
- `assumption`: used for economics or operational parameters that must be tested.
- `unknown`: must be field-validated.

Never present `assumption` as fact.

### 5.4 Normalized business profile

```json
{
  "name": "...",
  "business_type": "breakfast-cafe",
  "locations": [],
  "opening_hours": {},
  "service_modes": ["dine_in", "takeaway", "delivery", "reservation"],
  "customer_occasions": ["weekday breakfast", "weekend brunch", "tourist brunch", "remote work coffee"],
  "price_positioning": "mid-premium",
  "visual_positioning": [],
  "social_proof": {},
  "known_unknowns": []
}
```

### 5.5 Menu item

```json
{
  "name": "...",
  "category": "breakfast_main|toast|coffee|pastry|side|drink|bundle|other",
  "description": "...",
  "price": 0.0,
  "currency": "USD|IDR|EUR|GBP|unknown",
  "source_ids": ["ev_000001"],
  "photo_present": true,
  "review_mentions": 0,
  "estimated_food_cost_pct_range": [0.22, 0.35],
  "estimated_contribution_margin_range": [0.0, 0.0],
  "role": "core|differentiator|table_stakes|margin_engine|traffic_driver|operational_bottleneck",
  "confidence": "observed|strongly_inferred|weakly_inferred|assumption|unknown"
}
```

### 5.6 Unit economics model

```json
{
  "currency": "IDR",
  "average_ticket_range": [90000, 160000],
  "daily_orders_range": [80, 220],
  "gross_margin_range": [0.58, 0.72],
  "food_cost_pct_range": [0.28, 0.38],
  "beverage_cost_pct_range": [0.15, 0.25],
  "labor_cost_pct_range": [0.22, 0.35],
  "rent_pct_range": [0.08, 0.18],
  "seat_count_range": [25, 60],
  "seat_turns_by_daypart": {
    "weekday_breakfast": [1.5, 3.0],
    "weekend_brunch": [2.5, 5.0]
  },
  "break_even_daily_sales_range": [0, 0],
  "assumptions": [],
  "unknowns": []
}
```

---

## 6. Tool schemas and behavior

All tool handlers must:

- Accept `args: dict, **kwargs`.
- Return JSON string.
- Catch all exceptions.
- Never perform hidden network calls unless the tool name implies retrieval and the user/API config permits it.
- Preserve evidence IDs.
- Avoid generating unsupported facts.

### 6.1 `b2s_init_project`

Purpose:

Create a project folder and `project.json`.

Parameters:

```json
{
  "reference_business": "string",
  "business_type": "string",
  "reference_location": "string",
  "target_location": "string",
  "reference_urls": ["string"],
  "depth": "quick|standard|deep"
}
```

Returns:

```json
{
  "success": true,
  "project_id": "...",
  "project_dir": "...",
  "next_steps": []
}
```

### 6.2 `b2s_add_evidence`

Purpose:

Store an evidence item from web search, page extract, review text, social post, menu text, photo notes, user notes, or structured data.

Parameters:

```json
{
  "project_id": "string",
  "source_type": "WEBSITE|MENU|MAPS|REVIEW|SOCIAL|PHOTO|JOB|PRESS|PERMIT|COMPETITOR|USER|INFERRED",
  "source_name": "string",
  "url": "string",
  "title": "string",
  "raw_text": "string",
  "raw_json": {}
}
```

Returns evidence ID and extracted first-pass facts.

### 6.3 `b2s_import_web_snapshot`

Purpose:

Normalize already-fetched web content into evidence. In MVP, do not do web fetching here; let Hermes built-in web/search/browser tools fetch, then pass content into this tool. In V1, support configured adapters such as Firecrawl or Apify.

Parameters:

```json
{
  "project_id": "string",
  "url": "string",
  "html_or_text": "string",
  "source_hint": "website|menu|review|jobs|press|social|unknown"
}
```

### 6.4 `b2s_extract_menu`

Purpose:

Extract menu/offer items from text, HTML, OCR text, or structured JSON.

Parameters:

```json
{
  "project_id": "string",
  "source_evidence_ids": ["string"],
  "text": "string",
  "currency_hint": "string",
  "business_type": "string"
}
```

Returns:

- menu items
- price bands
- categories
- hero items
- add-on/bundle signals
- uncertainty report

### 6.5 `b2s_mine_reviews`

Purpose:

Mine customer reviews for praise, complaints, occasion, service failures, product mentions, repeat drivers, operational bottlenecks.

Parameters:

```json
{
  "project_id": "string",
  "reviews": [
    {
      "source": "string",
      "rating": 0,
      "date": "string",
      "text": "string",
      "url": "string"
    }
  ],
  "business_type": "string"
}
```

Returns:

- review themes
- customer occasions
- product mentions
- bottlenecks
- complaint vectors
- repeat drivers
- confidence by theme

### 6.6 `b2s_build_competitor_matrix`

Purpose:

Build a competitor matrix for local substitutes.

Parameters:

```json
{
  "project_id": "string",
  "competitors": [
    {
      "name": "string",
      "location": "string",
      "url": "string",
      "rating": 0,
      "review_count": 0,
      "price_level": "string",
      "menu_or_offer_summary": "string",
      "notes": "string"
    }
  ],
  "target_location": "string",
  "category": "string"
}
```

Returns:

- direct vs indirect competitors
- price positioning
- differentiation gaps
- local market saturation notes

### 6.7 `b2s_build_offer_map`

Purpose:

Convert menu/items/services into a strategic offer architecture.

Output categories:

```text
core_offer
differentiators
table_stakes
margin_engines
traffic_drivers
habit_loops
bottleneck_items
seasonal_or_limited_items
upsell_paths
```

### 6.8 `b2s_build_service_blueprint`

Purpose:

Generate a service blueprint with customer actions, frontstage, backstage, support systems, evidence, bottlenecks, and field-validation gaps.

Cafe default stages:

```text
discovery
arrival
queue_or_seating
order
await
consume
pay_or_close
repeat
```

Backstage layers:

```text
opening_prep
station_setup
order_intake
ticket_routing
coffee_station
hot_line
assembly
expediting
service_recovery
cleaning_reset
inventory_close
```

### 6.9 `b2s_estimate_unit_economics`

Purpose:

Build an assumption-based physical unit economics model.

Cafe/restaurant formulas:

```text
gross_sales = average_ticket * daily_orders
food_cost = food_sales * food_cost_pct
beverage_cost = beverage_sales * beverage_cost_pct
prime_cost = COGS + labor
contribution_margin = sales - variable_costs
break_even_sales = fixed_costs / gross_margin
orders_per_labor_hour = orders / labor_hours
sales_per_seat = daily_sales / seat_count
sales_per_square_foot = annual_sales / square_feet
```

Inputs:

```json
{
  "project_id": "string",
  "business_type": "string",
  "currency": "string",
  "average_ticket_range": [0, 0],
  "daily_orders_range": [0, 0],
  "food_cost_pct_range": [0, 0],
  "beverage_cost_pct_range": [0, 0],
  "labor_cost_pct_range": [0, 0],
  "rent_monthly_range": [0, 0],
  "other_fixed_monthly_range": [0, 0],
  "seat_count_range": [0, 0],
  "square_feet_range": [0, 0]
}
```

### 6.10 `b2s_generate_spec`

Purpose:

Write final `spec.md` from project evidence and analyses.

Parameters:

```json
{
  "project_id": "string",
  "template": "general|cafe|restaurant|retail|local_service",
  "include_citations": true,
  "include_unknowns": true,
  "non_infringing_mode": true
}
```

Output sections:

1. Executive reconstruction summary.
2. Reference business reality.
3. Target adaptation strategy.
4. Customer segments and occasions.
5. Business Model Canvas snapshot.
6. Offer/menu/service architecture.
7. Pricing and revenue mechanics.
8. Location and site criteria.
9. Physical layout and equipment model.
10. Service blueprint.
11. Staffing and labor model.
12. Supplier and inventory model.
13. Unit economics and break-even model.
14. Competitive landscape.
15. Moat and defensibility.
16. Complaint vectors and operating risks.
17. Legal/non-infringement guardrails.
18. Opening roadmap.
19. Field-validation checklist.
20. Evidence appendix.

### 6.11 `b2s_validate_claims`

Purpose:

Audit the generated spec for unsupported claims.

Checks:

- Every high-confidence claim has evidence.
- Any numeric model has assumptions and ranges.
- Unknown hidden operations are not stated as facts.
- Exact menu wording, brand slogans, and protected names are not copied into the proposed new concept.
- Legal/regulatory sections are flagged for local professional validation.

Returns:

```json
{
  "success": true,
  "claims_checked": 0,
  "unsupported_claims": [],
  "overconfident_claims": [],
  "copying_risks": [],
  "unknowns": [],
  "score": 0
}
```

### 6.12 `b2s_export_project`

Purpose:

Export project as markdown files, JSON evidence pack, and optionally HTML/PDF if the environment has tooling.

MVP export:

- `spec.md`
- `evidence.jsonl`
- `validation_report.md`
- `field_research_checklist.md`

V1 export:

- `spec.html`
- `spec.pdf`
- `unit_economics.csv`
- `business_canvas.html`

---

## 7. Skill bundles

### 7.1 `business-to-spec/SKILL.md`

Purpose:

Main orchestrator for physical business reconstruction.

Trigger phrases:

- "business to spec"
- "reverse engineer this business"
- "recreate a similar business"
- "physical business spec"
- "breakfast cafe spec"
- "make a blueprint from this business"

Behavior:

1. Determine if the target is physical or software.
2. If physical, use this skill. If software/SaaS, say this skill is not optimized and suggest a SaaS-specific skill.
3. Initialize project with `b2s_init_project`.
4. Run public evidence collection using Hermes web/search/browser tools and `b2s_add_evidence`.
5. Load a sector skill if available, e.g. `b2s-cafe`.
6. Generate analysis artifacts.
7. Generate `spec.md`.
8. Run validation audit.
9. Output links/paths and a concise summary.

Important rules:

- Do not invent hidden facts.
- Use observed/inferred/assumption/unknown labels.
- Prefer ranges over point estimates.
- Treat this as reconstruction of a model, not cloning of protected expression.
- Do not copy menu text, brand language, exact visual identity, logos, or protected trade dress.

### 7.2 `b2s-cafe/SKILL.md`

Purpose:

Breakfast cafe / coffee shop sector pack.

Must analyze:

- Daypart focus: weekday breakfast, weekend brunch, remote work, tourist breakfast, grab-and-go.
- Offer architecture: espresso, filter, breakfast mains, toast/sandwich, pastry, sides, beverages, retail beans, catering.
- Bottlenecks: espresso station, hot line, cashier queue, seating, dishwashing, delivery order disruption.
- Equipment: espresso machine, grinders, batch brewer, refrigeration, display case, oven, griddle/combi, dishwasher, POS, QR ordering.
- Staffing: barista, line cook, prep, cashier/server, runner, manager.
- Unit economics: average ticket, daily orders, seat turns, COGS, labor, rent, packaging, delivery fees.
- Habit loops: morning routine, loyalty, neighborhood regulars, social brunch photos.

### 7.3 `b2s-restaurant/SKILL.md`

Purpose:

General restaurant sector pack.

Must include:

- Restaurant type detection: QSR, fast casual, casual, fine dining, bakery, bar, delivery-heavy.
- Menu engineering.
- Reservation/walk-in/order flow.
- Kitchen line model.
- Dining room model.
- Delivery/takeout economics.
- Prime cost model.

### 7.4 `b2s-retail/SKILL.md`

Purpose:

Retail storefront pack.

Must include:

- Product category architecture.
- Merchandising and store layout.
- Inventory turns.
- Supplier model.
- Basket size.
- Footfall and conversion assumptions.
- Visual merchandising.
- Local demand and competitors.

### 7.5 `b2s-local-service/SKILL.md`

Purpose:

Local services pack.

Must include:

- Service packages.
- Booking funnel.
- Labor capacity.
- Service-area radius.
- Dispatch/travel constraints if applicable.
- Review and referral loops.
- Local SEO dependency.
- Repeat service economics.

### 7.6 `b2s-evidence-audit/SKILL.md`

Purpose:

Claim validation and evidence quality.

Must include:

- Evidence coverage matrix.
- Unsupported claims.
- Overconfident inferences.
- Missing source categories.
- Data freshness.
- Copying/legal risks.
- Field validation plan.

### 7.7 `b2s-field-validation/SKILL.md`

Purpose:

Turn unknowns into field research tasks.

Output:

- Mystery-shop checklist.
- Menu price capture checklist.
- Peak-hour observation sheet.
- Competitor visit guide.
- Supplier quote checklist.
- Contractor/equipment quote checklist.
- Permit checklist.
- Interview scripts for customers/operators/staff.

### 7.8 `b2s-refresh-monitor/SKILL.md`

Purpose:

Scheduled monitoring loop.

Use when user asks to keep a business spec current.

Monitors:

- Menu changes.
- Price changes.
- Opening hours.
- Review themes.
- New competitors.
- Social/content shifts.
- Hiring signals.
- Location expansion/franchise signals.

---

## 8. Agentic loops

### 8.1 End-to-end deep spec loop

```text
1. Intake
   - reference business
   - target location
   - business type
   - output depth
   - adaptation goal

2. Project initialization
   - create project
   - create evidence store
   - choose sector skill

3. Public surface collection
   - website
   - menu
   - maps/local profile
   - reviews
   - social
   - photos
   - press
   - jobs
   - delivery/reservation/ordering surfaces
   - local competitors

4. Evidence normalization
   - deduplicate
   - classify source type
   - extract facts
   - attach confidence

5. Sector decomposition
   - offer map
   - customer occasions
   - service model
   - physical stack
   - staffing
   - suppliers
   - unit economics
   - competitor matrix

6. Reconstruction synthesis
   - write spec
   - write roadmap
   - write validation checklist

7. Claim validation
   - unsupported claims audit
   - overconfidence audit
   - non-infringement audit
   - unknowns register

8. Export
   - markdown outputs
   - JSON evidence pack
   - optional HTML/PDF

9. Optional refresh
   - schedule monitoring
   - update project brief
   - flag changes
```

### 8.2 Quick loop

Use for fast answer.

```text
1. Init project
2. Collect website/menu/maps/reviews only
3. Generate business model snapshot
4. Generate top-level spec skeleton
5. List missing evidence
```

Target runtime: one short session.

### 8.3 Standard loop

Use for most users.

```text
1. Init
2. Collect website/menu/maps/reviews/social/competitors
3. Build offer map, service blueprint, unit economics ranges
4. Write spec
5. Validate claims
```

### 8.4 Deep loop

Use for serious rebuild plans.

```text
1. Standard loop
2. Add photos/layout inference
3. Add jobs/staffing signals
4. Add permit/regulatory checklist
5. Add supplier/equipment model
6. Add local market/trade-area analysis
7. Add field validation checklist
8. Add 30/60/90/180-day opening roadmap
```

### 8.5 Refresh loop

```text
1. Re-fetch selected source classes
2. Compare normalized outputs to prior version
3. Flag material changes
4. Update spec sections
5. Append change log
6. Notify only if material changes exist
```

Material changes:

- Menu price changes above threshold.
- New menu category.
- Review complaint spike.
- Opening hours changes.
- New nearby competitor.
- Hiring for new roles.
- New location/franchise signal.

---

## 9. Source collection strategy

### 9.1 Source priority by physical business type

For a cafe:

1. Official website.
2. Official menu/order page.
3. Google Business Profile / Maps listing.
4. Google review snippets or API-backed reviews if available.
5. Menu photos.
6. Instagram/TikTok public posts.
7. Delivery app listing.
8. Tripadvisor/Yelp/local food blogs.
9. Job posts.
10. Press/interviews.
11. Nearby competitors.
12. Local permit/regulatory pages.

### 9.2 Source adapter interface

Create an adapter base class:

```python
class SourceAdapter:
    name: str
    requires_env: list[str]

    def is_available(self) -> bool:
        raise NotImplementedError

    def search(self, query: str, **kwargs) -> list[dict]:
        raise NotImplementedError

    def fetch(self, url: str, **kwargs) -> dict:
        raise NotImplementedError
```

Adapters:

- `HermesManualAdapter`: accepts content passed by the agent.
- `WebAdapter`: generic website fetch/extract if allowed.
- `FirecrawlAdapter`: optional.
- `ApifyAdapter`: optional for Google Maps/social/reviews/delivery pages.
- `SerpApiAdapter`: optional for search/maps-like result discovery.
- `GooglePlacesAdapter`: optional for structured places data.
- `YelpFusionAdapter`: optional.
- `LocalSEODataAdapter`: optional MCP/data layer later.

Do not block MVP on paid APIs.

---

## 10. Evidence and anti-hallucination rules

### 10.1 Fact extraction

Every extracted fact must have:

- source ID
- source type
- quote or structured field
- confidence label
- captured date
- freshness status

### 10.2 Final spec claim rules

Rules:

1. Any direct description of the reference business needs evidence.
2. Any hidden operating detail must be marked inferred/assumption/unknown.
3. Any number must be a range unless directly sourced.
4. Any legal/regulatory note must be framed as a checklist item requiring local verification.
5. Any final recommendation must identify its evidence base or assumption base.
6. Do not copy exact menu copy or brand language into the recreated business.
7. Do not output exact recipes unless the source recipe is public and safe to adapt; even then, produce category-level product architecture, not proprietary copycat recipes.

### 10.3 Evidence coverage score

Compute approximate coverage:

```text
coverage_score = weighted_available_sources / weighted_required_sources
```

Required source weights for cafe:

```json
{
  "official_website": 15,
  "menu_prices": 20,
  "maps_profile": 10,
  "reviews": 15,
  "competitors": 15,
  "photos": 10,
  "social": 5,
  "jobs": 5,
  "permits_or_local_rules": 5
}
```

Coverage labels:

```text
0-30: weak, speculative
31-55: partial, many unknowns
56-75: usable directional spec
76-90: strong public reconstruction
91-100: strong public reconstruction plus validation inputs
```

---

## 11. Physical business spec template

Final `spec.md` should use this structure:

```markdown
# Business-to-Spec: [Reference] -> [Target Concept]

## 1. Executive reconstruction
- What this business appears to be
- What should be recreated at the model level
- What must not be copied
- Confidence summary

## 2. Reference business reality
- Category
- Customer occasions
- Core promise
- Publicly visible proof
- Observed vs inferred facts

## 3. Target adaptation thesis
- Similarity target
- Differentiation angle
- Target customer
- Target location logic
- Non-infringing positioning

## 4. Business Model Canvas snapshot
- Customer segments
- Value propositions
- Channels
- Customer relationships
- Revenue streams
- Key resources
- Key activities
- Key partners
- Cost structure

## 5. Offer architecture
- Core offer
- Differentiators
- Table stakes
- Margin engines
- Traffic drivers
- Upsell paths
- Seasonal/limited items
- Do-not-copy notes

## 6. Menu/service model
- Categories
- Price bands
- Hero products by category
- Bundle/add-on strategy
- Prep complexity
- Operational bottlenecks

## 7. Customer journey
- Discovery
- Arrival
- Ordering
- Waiting
- Consumption/service delivery
- Payment
- Repeat loop

## 8. Service blueprint
- Customer actions
- Frontstage actions
- Backstage actions
- Support systems
- Failure points
- Recovery actions

## 9. Location and site criteria
- Trade-area type
- Neighbor anchors
- Visibility
- Access/parking/transit
- Seating/capacity requirements
- Site risks

## 10. Physical layout and equipment
- FOH zones
- BOH zones
- Equipment list
- Storage requirements
- Throughput constraints
- Optional nice-to-haves

## 11. Staffing model
- Roles
- Shift coverage
- Peak-hour model
- Training needs
- Hiring sequence

## 12. Supplier and inventory model
- Supplier categories
- Ordering cadence
- Spoilage risks
- Substitution risks
- Packaging

## 13. Unit economics
- Average ticket range
- Gross margin range
- COGS assumptions
- Labor assumptions
- Rent sensitivity
- Break-even daily sales
- Throughput sensitivity
- Scenario table

## 14. Competitive landscape
- Direct competitors
- Indirect substitutes
- Price positioning
- Differentiation gaps
- White-space opportunities

## 15. Moat and defensibility
- Location moat
- Brand/community moat
- Operational consistency
- Supplier access
- Review density
- Habit loops
- What is easy to copy
- What is hard to copy

## 16. Complaint vectors and risk register
- Likely customer complaints
- Operational failure points
- Economics risks
- Regulatory risks
- Seasonality risks

## 17. Opening roadmap
- 0-30 days: validation and site shortlist
- 31-60 days: design, menu, suppliers, permits
- 61-90 days: fit-out, hiring, SOPs
- 91-120 days: soft launch
- 121-180 days: optimization

## 18. Field validation checklist
- Mystery shopping
- Peak-hour observation
- Competitor visits
- Supplier quotes
- Equipment quotes
- Permit check
- Customer interviews

## 19. Non-infringement guardrails
- Do not copy name/logo/slogan
- Do not copy menu text
- Do not copy exact visual identity or trade dress
- Do not claim affiliation
- Do not use private/confidential data
- Recreate pattern, not expression

## 20. Evidence appendix
- Source list
- Evidence coverage score
- Observed facts
- Inferred facts
- Assumptions
- Unknowns
```

---

## 12. Cafe-specific reconstruction logic

### 12.1 Cafe offer roles

Classify items into:

```text
core: coffee, breakfast mains, popular brunch items
differentiator: signature dish, local ingredient, design/ambience, specialty drink
table_stakes: wifi, card payment, takeaway, clean bathroom, stable hours
margin_engine: coffee, pastries, sides, add-ons, bottled drinks, retail beans
traffic_driver: photogenic dish, famous brunch item, low-friction breakfast combo
bottleneck: espresso drinks, eggs, pancakes, complex plating, seating
```

### 12.2 Breakfast cafe operating constraints

Always model:

- Morning rush from 7:00-10:30.
- Weekend brunch peak from 9:30-13:00.
- Espresso throughput.
- Hot line throughput.
- Seat turns.
- Queue tolerance.
- Dishwashing/reset capacity.
- Delivery orders disrupting dine-in service.
- Prep dependency for sauces, baked goods, cut produce, batch items.

### 12.3 Cafe equipment taxonomy

Minimum:

- 2-group or 3-group espresso machine.
- Commercial grinders.
- Batch brewer or pour-over station.
- Under-counter refrigeration.
- Display case.
- POS terminal.
- Receipt/kitchen printers or KDS.
- Blender if smoothies.
- Ice machine.
- Dishwasher/glasswasher.
- Prep tables.
- Hot line equipment: griddle, induction, range, oven, combi oven depending on menu.
- Storage shelving.

### 12.4 Cafe staffing model

Roles:

- General manager / owner-operator.
- Shift lead.
- Barista.
- Cashier/server.
- Line cook.
- Prep cook.
- Runner/busser.
- Dishwasher/utility.

MVP staffing outputs should use ranges and show daypart coverage.

### 12.5 Cafe economics model

Inputs:

- Average ticket.
- Orders per day.
- Mix: coffee only, coffee + pastry, breakfast main + coffee, brunch table.
- Food cost by category.
- Beverage cost.
- Labor hours.
- Rent.
- Utilities.
- Packaging.
- Delivery fees.
- Waste.

Outputs:

- Daily sales range.
- Gross margin range.
- Prime cost range.
- Break-even daily sales.
- Orders needed per day to break even.
- Sensitivity to rent and labor.
- Peak-hour throughput target.

---

## 13. Commands

### 13.1 `/b2s start`

```text
/b2s start "Reference Business" --type breakfast-cafe --reference-location "Seminyak, Bali" --target-location "Canggu, Bali"
```

Creates project and prints collection checklist.

### 13.2 `/b2s quick`

```text
/b2s quick "Reference Business" --type cafe --location "City"
```

Runs quick loop and outputs a compact snapshot.

### 13.3 `/b2s spec`

```text
/b2s spec "Reference Business" --type cafe --target "City" --depth standard
```

Runs full or partial E2E loop depending on configured tools.

### 13.4 `/b2s collect`

```text
/b2s collect <project_id> --sources website,menu,reviews,competitors,social,jobs
```

Runs collection plan. The command handler should dispatch to built-in web tools if available or print instructions when not available.

### 13.5 `/b2s audit`

```text
/b2s audit <project_id>
```

Runs evidence and claim validation.

### 13.6 `/b2s refresh`

```text
/b2s refresh <project_id>
```

Re-runs selected sources and appends change log.

### 13.7 `/b2s field-plan`

```text
/b2s field-plan <project_id>
```

Creates field validation checklist.

---

## 14. Implementation milestones

### Milestone 1: Plugin skeleton

Tasks:

- Create repository and plugin structure.
- Create `plugin.yaml`.
- Implement `__init__.py` registration.
- Implement empty schemas and stub handlers.
- Register bundled skills.
- Add `/b2s` slash command.
- Add basic tests that import plugin without Hermes runtime.

Acceptance:

- Hermes can enable plugin.
- Tools appear in registry.
- Skills are loadable.
- `/b2s help` returns command list.

### Milestone 2: Storage and evidence layer

Tasks:

- Implement project directory resolver.
- Implement `project.json` creation.
- Implement `evidence.jsonl` append/read.
- Implement evidence IDs and fact IDs.
- Implement source type enum.
- Implement confidence labels.
- Implement evidence coverage scoring.

Acceptance:

- `b2s_init_project` creates project.
- `b2s_add_evidence` stores evidence.
- Evidence can be read back and summarized.
- Malformed input returns JSON error, not exception.

### Milestone 3: Cafe MVP analyzers

Tasks:

- Implement menu extraction from plain text.
- Implement menu category detection.
- Implement price band extraction.
- Implement review theme mining using deterministic keyword + optional LLM-assisted structure via agent loop.
- Implement offer map.
- Implement cafe service blueprint template.
- Implement basic unit economics model.

Acceptance:

- Given fixture menu/reviews, plugin outputs offer map, review themes, and unit economics ranges.
- No unsupported point estimates.
- All claims reference evidence IDs or assumptions.

### Milestone 4: Spec generator and validator

Tasks:

- Implement markdown template renderer.
- Implement evidence appendix.
- Implement validation audit.
- Implement non-infringement checker for exact phrase reuse from menu/website evidence.
- Implement unknowns register.

Acceptance:

- `b2s_generate_spec` writes `outputs/spec.md`.
- `b2s_validate_claims` flags unsupported claims.
- Spec contains observed/inferred/assumption/unknown markers.

### Milestone 5: Skill orchestration

Tasks:

- Write `business-to-spec/SKILL.md`.
- Write `b2s-cafe/SKILL.md`.
- Write `b2s-evidence-audit/SKILL.md`.
- Write `b2s-field-validation/SKILL.md`.
- Update `/b2s spec` command to instruct agent loop.

Acceptance:

- Natural language request triggers skill.
- Agent asks for missing critical inputs only when necessary.
- Agent can run quick/standard/deep modes.

### Milestone 6: Optional source adapters

Tasks:

- Implement adapter interface.
- Implement manual adapter.
- Implement Firecrawl adapter if key exists.
- Implement Apify adapter if key exists.
- Implement SerpAPI adapter if key exists.
- Implement Google Places adapter if key exists.
- Implement Yelp adapter if key exists.

Acceptance:

- Plugin works without paid keys.
- If keys are absent, tools return actionable unavailable messages.
- If keys exist, adapters store normalized evidence.

### Milestone 7: Scheduled refresh

Tasks:

- Implement refresh manifest per project.
- Implement comparison/diff output.
- Implement material-change detector.
- Add `b2s-refresh-monitor` skill.
- Document how to schedule Hermes automations/cron around `/b2s refresh`.

Acceptance:

- Refresh compares old/new evidence.
- Change log is appended.
- Only material changes produce notification-style summary.

### Milestone 8: Sector expansion

Add skills and analyzers for:

- Restaurant general.
- Retail.
- Local service.
- Wellness/fitness.
- Hospitality-lite.

Acceptance:

- Sector-specific spec outputs vary correctly.
- Shared evidence and validation layers remain common.

---

## 15. Testing plan

### 15.1 Unit tests

- `test_project_slug_generation`
- `test_init_project_creates_files`
- `test_add_evidence_jsonl_append`
- `test_confidence_enum_validation`
- `test_menu_price_extraction`
- `test_review_theme_mining`
- `test_unit_economics_break_even`
- `test_spec_writer_sections`
- `test_claim_validator_flags_unknowns`
- `test_non_infringement_reuse_detection`

### 15.2 Fixture tests

Use fixtures for a fictional cafe:

- `cafe_menu_text.txt`
- `cafe_reviews.json`
- `cafe_profile.json`
- `competitors.json`

Expected artifacts:

- `offer_map.json`
- `service_blueprint.md`
- `unit_economics.md`
- `spec.md`
- `validation_report.md`

### 15.3 Integration tests

Mock Hermes tool context:

- Register plugin.
- Call each handler.
- Ensure JSON string return.
- Ensure errors are caught.
- Ensure skill files are registered.

### 15.4 Golden output tests

For a known fixture, compare generated spec to a stable snapshot with tolerance for timestamps.

---

## 16. Safety, legal, and compliance guardrails

The plugin must enforce these rules in both tools and skills:

1. Use public data, user-provided data, or licensed API data only.
2. Respect robots.txt and platform terms where applicable.
3. Do not bypass paywalls, login walls, CAPTCHAs, or access controls.
4. Do not copy protected brand assets, exact menu text, slogans, proprietary layouts, trade dress, or recipes.
5. Do not imply affiliation with the reference business.
6. Do not present hidden operations as facts.
7. Do not provide legal advice; output permit/regulatory checklists for local verification.
8. Redact personal data from reviews unless necessary and public; do not store reviewer names by default.
9. Store API keys only in environment/config; never in project files.
10. Include an evidence appendix and unknowns register.

---

## 17. MVP scope decision

Build MVP without external paid APIs.

MVP input modes:

1. User provides business name and URLs.
2. Agent uses Hermes built-in web/search/browser tools, if available.
3. Agent passes fetched content into plugin tools.
4. Plugin handles normalization, analysis, spec generation, and validation.

MVP plugin tools should not need network access. This makes it robust and portable.

V1 adds optional adapters.

---

## 18. Definition of done

The first release is complete when this works:

```text
/b2s spec "Example Breakfast Cafe" --type breakfast-cafe --reference-location "Seminyak, Bali" --target-location "Canggu, Bali" --depth standard
```

And produces:

```text
project.json
evidence.jsonl
normalized/business_profile.json
normalized/menu_items.json
analysis/offer_architecture.md
analysis/service_blueprint.md
analysis/unit_economics.md
outputs/spec.md
outputs/validation_report.md
outputs/field_research_checklist.md
```

Quality requirements:

- Evidence coverage score included.
- Every direct reference claim has evidence.
- Every hidden operation is marked inferred/assumption/unknown.
- Numeric model uses ranges.
- Non-infringement guardrails included.
- Spec is actionable enough for a founder/operator to start validation and planning.

---

## 19. Future enhancements

### 19.1 Multimodal/photo inference

Add optional photo analyzer for:

- seating count estimate
- equipment hints
- layout hints
- ambiance/style signals
- queue/counter model

Always mark as inferred.

### 19.2 Geospatial/trade-area model

Add:

- competitor density
- footfall proxies
- anchor businesses
- tourist/local mix
- parking/transit/access
- neighborhood price positioning

### 19.3 Supplier and equipment quote mode

Add tools to collect:

- equipment price ranges
- supplier categories
- fit-out rough-order-of-magnitude estimates
- lease/rent assumptions

### 19.4 Field research mobile mode

Generate checklists optimized for Telegram/mobile Hermes use:

- what photos to take
- what prices to record
- what to observe during peak hour
- what questions to ask suppliers

### 19.5 Business simulator

Scenario engine:

- optimistic / base / conservative
- sensitivity by rent, labor, average ticket, seat turns, delivery mix
- break-even and cash runway

### 19.6 Cross-business comparison

Allow multiple reference businesses:

```text
/b2s spec "Cafe A" "Cafe B" "Cafe C" --synthesize "premium breakfast cafe in Ubud"
```

Output synthesis:

- shared pattern
- differentiating elements
- best practices
- avoidable weaknesses
- combined spec

---

## 20. Initial coding order for the agent

Use this exact order:

1. Create repository structure.
2. Implement plugin registration with stubs.
3. Implement storage.
4. Implement evidence model.
5. Implement menu extraction MVP.
6. Implement review mining MVP.
7. Implement offer map MVP.
8. Implement service blueprint MVP.
9. Implement unit economics MVP.
10. Implement spec writer.
11. Implement validator.
12. Write cafe skill.
13. Write orchestrator skill.
14. Add command handler.
15. Add tests and fixtures.
16. Add docs.
17. Only then add optional external adapters.

Do not start with API integrations. The core value is the evidence-to-spec engine.

---

## 21. README outline

Create `README.md` with:

```markdown
# business-to-spec Hermes plugin

Reverse-engineer public physical businesses into non-infringing operating specs.

## Install

Copy or clone into ~/.hermes/plugins/business-to-spec, then enable it.

## Quick start

/b2s spec "Reference Cafe" --type breakfast-cafe --target "Canggu, Bali"

## What it produces

- spec.md
- evidence.jsonl
- validation_report.md
- field_research_checklist.md

## Supported sectors

- Cafe MVP
- Restaurant MVP
- Retail planned
- Local service planned

## Evidence rules

Observed, strongly inferred, weakly inferred, assumption, unknown.

## Non-infringement rules

Do not copy names, logos, trade dress, protected text, recipes, private data, or affiliation.

## Optional API providers

Firecrawl, Apify, SerpAPI, Google Places, Yelp, LocalSEOData.
```

---

## 22. Research bibliography

- Hermes plugin guide: https://hermes-agent.nousresearch.com/docs/developer-guide/plugins
- Hermes plugins overview: https://hermes-agent.nousresearch.com/docs/user-guide/features/plugins/
- Hermes skills system: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/skills.md
- Hermes repo: https://github.com/nousresearch/hermes-agent
- Agent Skills spec repo: https://github.com/agentskills/agentskills
- SaaS Reverse: https://github.com/veyralabsgroup/saas-reverse
- AI Restaurant Skills: https://github.com/findiacs/ai-restaurant-skills
- AI Restaurant Claude: https://github.com/zubair-trabzada/ai-restaurant-claude
- Restaurant Claude Skills: https://github.com/miron-tech/restaurant-claude-skills
- Restaurant Ops Analyzer: https://github.com/Sayemnyc/claude-skills-toolkit/blob/main/skills/restaurant-ops-analyzer/SKILL.md
- Local SEO Skills: https://github.com/garrettjsmith/localseoskills
- Business Model Canvas Skill: https://github.com/RogCP/claude-skill-business-model-canvas
- Startup Skill: https://github.com/ferdinandobons/startup-skill
- Startup Skills: https://github.com/bwerneckm/startup-skills
- PM Skills Claude Code: https://github.com/lucasgaravelli/pm-skills-claude-code
- Financial Unit Economics Skill: https://github.com/StanleyXie/claude-skill-collection/blob/main/skills/financial-unit-economics/SKILL.md
- Apify Data Extraction Skill: https://github.com/samehjarour/claude-skills
- Precoil EMT Skill: https://github.com/David-Precoil/testing-business-ideas-with-claude
- Strategyzer Business Model Canvas: https://www.strategyzer.com/library/the-business-model-canvas
- Service blueprint reference: https://www.uxatlas.io/methods/service-blueprint
- Menu engineering reference: https://thefenneclab.com/restaurant-operations/menu-engineering-calculator/
- Restaurant prime cost reference: https://pos.toasttab.com/blog/on-the-line/restaurant-prime-cost
