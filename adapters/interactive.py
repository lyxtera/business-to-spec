"""Human-in-the-loop collection prompts.

Design principle: paid-API adapters (Firecrawl, Apify, SerpAPI, Google
Places, Yelp Fusion) are optional, secondary automation. The primary,
default collection path is that the agent asks the human operator a
specific, concrete question for each evidence category; the human supplies
the answer (pasted text, a screenshot description, or a URL the agent can
fetch with Hermes web tools); the agent stores it with b2s_add_evidence /
b2s_import_web_snapshot.

This module maps each evidence source category to that concrete question so
tools/skills never have to fall back on a generic "no data available"
error - they always have a specific next question to relay to the human.
"""

from __future__ import annotations

SOURCE_TYPE_HUMAN_PROMPTS: dict[str, str] = {
    "WEBSITE": (
        "No adapter fetched this page. Ask the user: \"Can you open the reference "
        "business's official website and paste the homepage/about text (or describe "
        "what it says about hours, location, and offerings)?\""
    ),
    "MENU": (
        "No adapter fetched this page. Ask the user: \"Can you open the menu or order "
        "page (in person, on the website, or on a delivery app) and paste the item "
        "names, descriptions, and prices exactly as listed, category by category?\""
    ),
    "MAPS": (
        "No adapter fetched this listing. Ask the user: \"Can you open the Google Maps "
        "/ Google Business Profile listing for the reference business and paste: "
        "business name, category, address, phone, opening hours, star rating, and "
        "review count?\""
    ),
    "REVIEW": (
        "No adapter fetched reviews. Ask the user: \"Can you open the reviews section "
        "(Google Maps, Yelp, TripAdvisor, etc.) and paste 10-20 recent reviews "
        "(text + rating + date) so themes and complaints can be mined?\""
    ),
    "SOCIAL": (
        "No adapter fetched this profile. Ask the user: \"Can you open the business's "
        "Instagram/TikTok/Facebook profile and paste recent post captions, follower "
        "count, and which products/occasions are featured most?\""
    ),
    "PHOTO": (
        "Ask the user: \"Can you describe photos of the venue (seating count, "
        "counter/queue layout, equipment visible, ambience) from Google Maps photos or "
        "a site visit?\""
    ),
    "JOB": (
        "Ask the user: \"Can you check job boards (Indeed, LinkedIn, Glints, local "
        "boards) for open roles at the reference business and paste the role titles "
        "and descriptions?\""
    ),
    "PRESS": (
        "Ask the user: \"Can you search for press coverage or interviews about the "
        "reference business and paste relevant excerpts?\""
    ),
    "PERMIT": (
        "Ask the user: \"Can you check the local municipal/licensing authority site for "
        "permit and licensing requirements applicable to this business type and "
        "location?\""
    ),
    "COMPETITOR": (
        "Ask the user: \"Can you identify 3-5 nearby competitors (via Google Maps or "
        "local knowledge) and give name, location, rating, review count, price level, "
        "and offer summary for each?\""
    ),
}

_DEFAULT_PROMPT = (
    "No adapter is configured or the fetch failed. Ask the user to provide the "
    "relevant content directly (paste text, describe a screenshot, or give a URL to "
    "fetch with Hermes web tools), then store it with b2s_add_evidence."
)

# Aliases used by /b2s collect and the skills docs (lowercase category names)
# map onto the same SOURCE_TYPE_HUMAN_PROMPTS keys.
_CATEGORY_ALIASES: dict[str, str] = {
    "website": "WEBSITE",
    "menu": "MENU",
    "maps": "MAPS",
    "reviews": "REVIEW",
    "review": "REVIEW",
    "social": "SOCIAL",
    "photos": "PHOTO",
    "photo": "PHOTO",
    "jobs": "JOB",
    "job": "JOB",
    "press": "PRESS",
    "permits": "PERMIT",
    "permit": "PERMIT",
    "competitors": "COMPETITOR",
    "competitor": "COMPETITOR",
}


def human_prompt_for_source_type(source_type: str) -> str:
    """Return the concrete question to ask the human for a given
    evidence source_type (WEBSITE|MENU|MAPS|REVIEW|...)."""
    return SOURCE_TYPE_HUMAN_PROMPTS.get((source_type or "").strip().upper(), _DEFAULT_PROMPT)


def human_prompt_for_category(category: str) -> str:
    """Same mapping keyed by the lowercase category names used in
    /b2s collect and the skills docs (website, menu, maps, reviews, ...)."""
    key = _CATEGORY_ALIASES.get((category or "").strip().lower())
    if key:
        return SOURCE_TYPE_HUMAN_PROMPTS[key]
    return human_prompt_for_source_type(category)


def collection_checklist(categories: list[str]) -> list[dict[str, str]]:
    """Build a structured checklist (category + human question) for a set
    of categories, used by /b2s collect and b2s_init_project next_steps."""
    return [
        {"category": c.strip(), "ask_user": human_prompt_for_category(c)}
        for c in categories
        if c.strip()
    ]
