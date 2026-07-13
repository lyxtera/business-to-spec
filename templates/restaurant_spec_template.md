# Restaurant Spec Template

Restaurant-specific emphasis (QSR / fast-casual / casual / fine-dining / bakery / bar):
- Sub-type detection: fine_dining, bakery, bar, qsr, fast_casual, delivery_heavy, casual (see `detect_restaurant_type`)
- Flow: dine-in/reservation/walk-in/order flow appropriate to the detected sub-type
- Bottlenecks: kitchen ticket times, table turn rate, delivery-order disruption
- Equipment: range, oven, walk-in cooler, prep tables, dish pit, POS, reservation stand
- Unit economics: average ticket, prime cost (food+beverage+labor %), seat count, break-even daily sales, delivery-platform commission exposure

See spec_template.md for the full 20-section structure.
