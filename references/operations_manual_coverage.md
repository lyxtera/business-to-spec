# Operations Manual Coverage

Generic operations-manual coverage map for a physical food/beverage or retail business.
Used by the plugin to generate the SOP bundle outline (Section 18).

## Coverage areas (generic)

| Area | Typical SOPs |
|---|---|
| Opening | Unlock, alarm off, lights/HVAC, prep start, station setup, cash drawer open |
| Prep | Batch recipes (generic ratios), mise en place, labeling, rotation (FIFO) |
| Production | Order assembly, quality check, plating/packaging, handoff |
| Service | Greeting, ordering, payment, delivery handoff, recovery from complaints |
| Cleaning | Continuous clean, deep clean schedule, sanitization logs |
| Inventory | Receiving, storage, par check, counting, waste log |
| Ordering | Reorder points, supplier contact, PO approval |
| Cash / POS | Opening float, tenders, discounts, refunds, closeout, deposit |
| Training | Onboarding, role checklists, sign-off, refresher |
| Incident | Injury, fire, outage, data loss, PR issue, food-safety event |
| Maintenance | Equipment PM, pest control, facility repair |
| Closing | Breakdown, cleaning, lock, alarm, manager review, handover |

## Plugin behavior

`b2s_generate_fdd_grade_spec` emits one SOP outline block per area above, each with
purpose, owner role, frequency, trigger, inputs, outputs, and checklist items. Exact
recipe steps, proprietary formulations, and private checklists are NOT reproduced; the
plugin writes generic, independently implementable steps and flags any detail that
requires LOCAL_REQUIRED confirmation.
