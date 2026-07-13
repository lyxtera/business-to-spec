"""JSON schemas for business-to-spec Hermes tools."""

B2S_INIT_PROJECT = {
    "type": "function",
    "function": {
        "name": "b2s_init_project",
        "description": (
            "Create a business-to-spec project folder and project.json for "
            "reverse-engineering a reference physical business."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "reference_business": {
                    "type": "string",
                    "description": "Name of the reference business to study.",
                },
                "business_type": {
                    "type": "string",
                    "description": "Sector type, e.g. breakfast-cafe, restaurant, retail.",
                },
                "reference_location": {
                    "type": "string",
                    "description": "Where the reference business operates.",
                },
                "target_location": {
                    "type": "string",
                    "description": "Where the recreated business is planned.",
                },
                "reference_urls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional URLs for the reference business.",
                },
                "depth": {
                    "type": "string",
                    "enum": ["quick", "standard", "deep"],
                    "description": "Research depth for the project.",
                },
            },
            "required": ["reference_business", "business_type"],
        },
    },
}

B2S_ADD_EVIDENCE = {
    "type": "function",
    "function": {
        "name": "b2s_add_evidence",
        "description": (
            "Store an evidence item (web page, menu, review, photo notes, etc.) "
            "for a business-to-spec project."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "source_type": {
                    "type": "string",
                    "description": (
                        "WEBSITE|MENU|MAPS|REVIEW|SOCIAL|PHOTO|JOB|PRESS|"
                        "PERMIT|COMPETITOR|USER|INFERRED"
                    ),
                },
                "source_name": {"type": "string"},
                "url": {"type": "string"},
                "title": {"type": "string"},
                "raw_text": {"type": "string"},
                "raw_json": {"type": "object"},
            },
            "required": ["project_id", "source_type"],
        },
    },
}

B2S_IMPORT_WEB_SNAPSHOT = {
    "type": "function",
    "function": {
        "name": "b2s_import_web_snapshot",
        "description": (
            "Normalize already-fetched web content into evidence. "
            "Does not fetch URLs in MVP."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "url": {"type": "string"},
                "html_or_text": {"type": "string"},
                "source_hint": {
                    "type": "string",
                    "enum": [
                        "website",
                        "menu",
                        "review",
                        "jobs",
                        "press",
                        "social",
                        "unknown",
                    ],
                },
            },
            "required": ["project_id", "html_or_text"],
        },
    },
}

B2S_EXTRACT_MENU = {
    "type": "function",
    "function": {
        "name": "b2s_extract_menu",
        "description": "Extract menu/offer items from text, HTML, or structured JSON.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "source_evidence_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "text": {"type": "string"},
                "currency_hint": {"type": "string"},
                "business_type": {"type": "string"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_MINE_REVIEWS = {
    "type": "function",
    "function": {
        "name": "b2s_mine_reviews",
        "description": "Mine customer reviews for themes, complaints, and occasions.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "reviews": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "source": {"type": "string"},
                            "rating": {"type": "number"},
                            "date": {"type": "string"},
                            "text": {"type": "string"},
                            "url": {"type": "string"},
                        },
                    },
                },
                "business_type": {"type": "string"},
            },
            "required": ["project_id", "reviews"],
        },
    },
}

B2S_BUILD_COMPETITOR_MATRIX = {
    "type": "function",
    "function": {
        "name": "b2s_build_competitor_matrix",
        "description": "Build a competitor matrix for local substitutes.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "competitors": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "target_location": {"type": "string"},
                "category": {"type": "string"},
            },
            "required": ["project_id", "competitors"],
        },
    },
}

B2S_BUILD_OFFER_MAP = {
    "type": "function",
    "function": {
        "name": "b2s_build_offer_map",
        "description": "Convert menu/items into a strategic offer architecture.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_BUILD_SERVICE_BLUEPRINT = {
    "type": "function",
    "function": {
        "name": "b2s_build_service_blueprint",
        "description": "Generate a service blueprint with customer/frontstage/backstage layers.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "business_type": {"type": "string"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_ESTIMATE_UNIT_ECONOMICS = {
    "type": "function",
    "function": {
        "name": "b2s_estimate_unit_economics",
        "description": "Build an assumption-based physical unit economics model with ranges.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "business_type": {"type": "string"},
                "currency": {"type": "string"},
                "average_ticket_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "daily_orders_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "food_cost_pct_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "beverage_cost_pct_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "labor_cost_pct_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "rent_monthly_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "other_fixed_monthly_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "seat_count_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "square_feet_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
                "gross_margin_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                    "description": "Override gross margin directly; used for retail/local_service sectors instead of food/beverage cost %.",
                },
                "basket_size_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                    "description": "Retail sector only: items per transaction.",
                },
                "inventory_turns_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                    "description": "Retail sector only: annual inventory turns.",
                },
                "jobs_per_week_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                    "description": "Local-service sector only: completed jobs per week.",
                },
                "service_area_radius_km_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                    "description": "Local-service sector only: service-area radius in kilometers.",
                },
                "avg_travel_time_minutes_range": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                    "description": "Local-service sector only: average dispatch/travel time in minutes.",
                },
            },
            "required": ["project_id"],
        },
    },
}

B2S_GENERATE_SPEC = {
    "type": "function",
    "function": {
        "name": "b2s_generate_spec",
        "description": "Write final spec.md from project evidence and analyses.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "template": {
                    "type": "string",
                    "enum": ["general", "cafe", "restaurant", "retail", "local_service"],
                },
                "include_citations": {"type": "boolean"},
                "include_unknowns": {"type": "boolean"},
                "non_infringing_mode": {"type": "boolean"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_VALIDATE_CLAIMS = {
    "type": "function",
    "function": {
        "name": "b2s_validate_claims",
        "description": "Audit generated spec for unsupported or overconfident claims.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_EXPORT_PROJECT = {
    "type": "function",
    "function": {
        "name": "b2s_export_project",
        "description": "Export project artifacts as markdown and JSON evidence pack.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "formats": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id"],
        },
    },
}
