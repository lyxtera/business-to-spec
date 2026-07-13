# Source Adapter Rules

## Design principle: human-in-the-loop first, paid APIs are optional automation

The default, primary collection path does **not** depend on any paid API:

1. Try Hermes built-in web/search/browser tools to fetch a page.
2. Pass the fetched content into `b2s_import_web_snapshot` (or `b2s_add_evidence`
   directly for pasted text, reviews, job posts, etc.).
3. If a page cannot be fetched automatically (no browser tool available, the
   fetch fails, or the content requires login/paywall/CAPTCHA), **ask the user
   directly**. Every tool/command that can hit this situation returns a
   concrete `human_prompt` string (or `/b2s collect` prints one per category)
   naming exactly what to ask for - see `adapters/interactive.py`. Never
   silently give up with a generic "no data" message.
4. Store whatever the user provides via `b2s_add_evidence`.

Paid adapters (below) are an **optional, secondary** automation path for
users who have configured API keys. They speed up collection but are never
required, and every adapter degrades to the human-in-the-loop prompt on
failure or when unavailable.

## Optional adapters

Read from `os.environ` at runtime; NOT declared in `plugin.yaml` (no
`requires_env`), so the plugin loads and works with zero keys configured.

| Env var | Adapter | Used for |
|---|---|---|
| `FIRECRAWL_API_KEY` | `FirecrawlAdapter` (`adapters/firecrawl.py`) | `fetch()` - page scrape as markdown |
| `APIFY_TOKEN` | `ApifyAdapter` (`adapters/apify.py`) | `fetch()` - actor-based crawl |
| `SERPAPI_KEY` | `SerpApiAdapter` (`adapters/serpapi.py`) | `search()` - Google organic search results |
| `GOOGLE_PLACES_API_KEY` | `GooglePlacesAdapter` (`adapters/places.py`) | `search()` - structured local-business lookup |
| `YELP_API_KEY` | `YelpFusionAdapter` (`adapters/yelp.py`) | `search()` - structured local-business lookup |

Only `FirecrawlAdapter` and `ApifyAdapter` implement `fetch()` (arbitrary URL
-> content). `fetch_with_adapters(url, preferred=..., source_hint=...)` in
`adapters/__init__.py` tries `preferred` first if given, otherwise Firecrawl
then Apify, and always returns a `human_prompt` field alongside any failure.

`SerpApiAdapter`, `GooglePlacesAdapter`, and `YelpFusionAdapter` implement
`search()` only (they return structured listings, not raw page content).
`adapters/maps.py::search_local_business(query, location)` tries Google
Places, then Yelp, then SerpAPI, in that order, skipping any adapter that
isn't configured or that returns only errors.

## Known correctness details (fixed 2026; keep in sync with code)

- **Apify**: actor IDs must use the `username~actor-name` form (tilde), not
  the `username/actor-name` form shown in the Apify Store UI. The default
  actor is `apify~website-content-crawler`; passing `/` is auto-normalized
  to `~`.
- **Firecrawl**: requests `formats: ["markdown"]` explicitly and checks the
  top-level `success` field - Firecrawl can return HTTP 200 with
  `{"success": false, "error": "..."}`.
- **Google Places**: uses the legacy Text Search API
  (`maps/api/place/textsearch/json`). Google is migrating to "Places API
  (New)" (`POST https://places.googleapis.com/v1/places:searchText` with an
  `X-Goog-Api-Key` header and a required `X-Goog-FieldMask`); some newly
  created GCP projects may not have the legacy API enabled, which surfaces
  as a `REQUEST_DENIED` status - the adapter now returns that as an error
  instead of an empty list.
- **Yelp Fusion**: requires `location` (a city/area string) or
  `latitude`+`longitude`; calling without either now fails fast with a clear
  message instead of sending an incomplete request that Yelp rejects.
- **SerpAPI**: surfaces the top-level `error` field (e.g. invalid key, out of
  searches) instead of returning an empty result list.
- API keys are sent as headers where the provider supports it (Firecrawl,
  Yelp use `Authorization: Bearer`); Apify, SerpAPI, and legacy Google Places
  only support query-string keys, so avoid logging raw request URLs for
  those three.

## Fetch adapter names (for the `adapter` param / `preferred` kwarg)

`manual`, `web`, `firecrawl`, `apify`, `serpapi`, `google_places`, `yelp`.

## Safety

- `fetch_with_adapters` rejects non-`http(s)` URL schemes and obvious
  loopback/link-local/private-IP hosts before calling any adapter
  (`adapters/__init__.py::is_safe_fetch_url`) as a minimal SSRF guard. This
  is a best-effort client-side check, not a substitute for the adapters'
  own protections.
- Respect robots.txt and each platform's terms of service.
- Never bypass paywalls, login walls, or CAPTCHAs; if content is behind one,
  fall back to the human-in-the-loop prompt.

Plugin works fully without any paid API keys.
