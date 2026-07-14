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
                    "enum": ["quick", "standard", "deep", "fdd_grade"],
                    "description": "Research depth for the project. Use 'fdd_grade' for a 29-section + 10-appendix franchise-disclosure-grade spec.",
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

B2S_GENERATE_FDD_GRADE_SPEC = {
    "type": "function",
    "function": {
        "name": "b2s_generate_fdd_grade_spec",
        "description": (
            "Assemble an FDD-grade reconstruction spec (FDDGradeSpec) from "
            "analyzed input: startup_costs, site_criteria, operating_stack, "
            "sops, and unit_economics_scenarios. Missing labels default to "
            "UNKNOWN and missing sub-models become empty lists; nothing is "
            "fabricated. Returns the structured spec with coverage_pct and an "
            "evidence_summary by label."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "spec_id": {"type": "string"},
                "reference_business": {"type": "string"},
                "business_type": {"type": "string"},
                "generated_at": {"type": "string"},
                "startup_costs": {"type": "array", "items": {"type": "object"}},
                "site_criteria": {"type": "array", "items": {"type": "object"}},
                "operating_stack": {"type": "array", "items": {"type": "object"}},
                "sops": {"type": "array", "items": {"type": "object"}},
                "unit_economics_scenarios": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["project_id"],
        },
    },
}

B2S_GAP_CHECK_FDD_GRADE = {
    "type": "function",
    "function": {
        "name": "b2s_gap_check_fdd_grade",
        "description": (
            "Check an FDD-grade spec for missing 29 sections / 10 appendices "
            "and unlabeled claims. Accepts either a rendered markdown string or "
            "a structured FDDGradeSpec (object). Returns passed plus lists of "
            "missing sections, missing appendices, and unlabeled claims."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "spec": {
                    "description": (
                        "Either a markdown string of the full 29-section spec, "
                        "or a structured FDDGradeSpec object (dict)."
                    ),
                    "oneOf": [
                        {"type": "string"},
                        {"type": "object"},
                    ],
                },
            },
            "required": ["spec"],
        },
    },
}

B2S_GENERATE_OPENING_PLAYBOOK = {
    "type": "function",
    "function": {
        "name": "b2s_generate_opening_playbook",
        "description": (
            "Produce an opening runbook (OpeningPlaybook) sequenced from SOP "
            "items and operating-stack items. Missing data surfaces as "
            "UNKNOWN-labeled derived steps rather than invented procedures. "
            "Each step carries its source item's evidence label."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "playbook_id": {"type": "string"},
                "reference_business": {"type": "string"},
                "business_type": {"type": "string"},
                "generated_at": {"type": "string"},
                "sops": {"type": "array", "items": {"type": "object"}},
                "operating_stack": {"type": "array", "items": {"type": "object"}},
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

B2S_BUILD_FDD_MODELS = {
    "type": "function",
    "function": {
        "name": "b2s_build_fdd_models",
        "description": (
            "Run the seven FDD-grade analyzers (menu, unit economics, operating "
            "stack, location/site criteria, service blueprint SOPs, claim "
            "guardrails, and spec aggregation) and assemble a populated "
            "FDDGradeSpec. Every sub-model carries an EvidenceLabel and the "
            "startup costs / scenarios use low/base/high ranges. Writes the "
            "structured JSON and a 29-section markdown spec."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "business_type": {"type": "string"},
                "target_location": {"type": "string"},
                "include_guardrails": {"type": "boolean"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_ESTIMATE_UNIT_ECONOMICS_FDD = {
    "type": "function",
    "function": {
        "name": "b2s_estimate_unit_economics_fdd",
        "description": (
            "FDD-grade unit economics: produce StartupCostLineItem rows with "
            "low/base/high amounts and UnitEconomicsScenario rows (low/base/"
            "high), each evidence-labeled. Returns the structured lists and "
            "writes unit_economics_fdd.json."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "business_type": {"type": "string"},
                "currency": {"type": "string"},
            },
            "required": ["project_id"],
        },
    },
}

B2S_BUILD_FDD_GUARDRAILS = {
    "type": "function",
    "function": {
        "name": "b2s_build_fdd_guardrails",
        "description": (
            "Build the FDD-grade non-infringement guardrail register: "
            "trademark, copyright, and hidden-fact hazard flags, plus any "
            "dynamic verbatim-reuse warnings. Returns the structured flags and "
            "writes fdd_guardrails.json."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
            },
            "required": ["project_id"],
        },
    },
}
