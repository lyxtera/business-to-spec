# Operations Manual Outline

Generate one SOP block per area. Each block lists purpose, owner role, frequency,
trigger, required inputs, required outputs, and checklist items.

## Areas

1. Opening — unlock, alarm, HVAC, prep start, station setup, cash open
2. Closing — breakdown, cleaning, lock, alarm, manager review
3. Prep — batch, mise en place, labeling, FIFO rotation
4. Cleaning — continuous clean, deep clean, sanitization logs
5. Inventory — receiving, storage, par check, count, waste log
6. Ordering — reorder points, supplier contact, PO approval
7. Training — onboarding, role checklists, sign-off, refresher
8. Incident — injury, fire, outage, data loss, PR, food-safety event
9. Cash / POS closeout — float, tenders, discounts, refunds, deposit

Each SOP item in the spec uses the `SOPItem` model:
`{name, purpose, owner_role, frequency, trigger, required_inputs, required_outputs, checklist_items, evidence_label}`.
Exact recipes and proprietary steps are NOT reproduced; write generic, independently
implementable steps.
