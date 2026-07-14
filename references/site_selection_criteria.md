# Site Selection Criteria

Generic site-selection criteria for a cafe / quick-service food business. The plugin
generates a `SiteCriteria` model from these dimensions; all specific values are
ASSUMPTION or LOCAL_REQUIRED unless observed in evidence.

## Dimensions

| Dimension | What to evaluate | Typical signal |
|---|---|---|
| Trade area | Residential / tourist / mixed / commercial | Footfall, anchors nearby |
| Target customer flow | Commuters, tourists, locals, students | Nearby venues, transit |
| Required frontage | Visible street frontage, window line | Photos, maps |
| Seating capacity range | Covers needed at peak | Concept type, daypart |
| Kitchen / BOH needs | Dry, cold, freezer, prep, dish | Menu complexity |
| Parking / transit | Car, scooter, transit stop | Maps, local rules |
| Visibility | Signage rights, sightlines | Street view |
| Utility needs | 3-phase power, water, drainage, gas | Equipment list |
| Zoning / permit flags | F&B allowed, extraction, outdoor seating | LOCAL_REQUIRED |
| Rent ceiling | Max rent as % of projected revenue | LOCAL_REQUIRED |

## Plugin behavior

`b2s_generate_fdd_grade_spec` produces a SiteCriteria block and a Section 8 narrative.
Where the reference business location is known, observed traits are labeled OBSERVED;
target-market traits are INFERRED_STRONG / ASSUMPTION; jurisdiction-specific rules are
LOCAL_REQUIRED.
