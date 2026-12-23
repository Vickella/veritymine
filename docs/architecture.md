# VerityMine Functional & Technical Architecture

## Operational Hierarchy
`Company` → `Mine` → `Mining Claim` / `Project` → `Mine Working Area` → `Mine Production Log` / `Weighbridge Ticket` → `Stockpile` → `Mineral Processing Log` → `Mineral Dispatch` → `Mineral Settlement`.

This hierarchy is enforced server-side via `veritymine.utils.security.validate_mine_hierarchy` and client-side via `veritymine.setup_mine_filters`.

## Native ERPNext Integration
- **Projects**: Native `Project` extended with `custom_is_mining_project`, `custom_mine`, `custom_mining_claim`, `custom_working_area`, `custom_mineral`, `custom_operating_model`, `custom_project_phase`.
- **Inventory**: Native `Item`, `Batch`, `Warehouse`, and `Stock Entry` (`Material Receipt`, `Material Transfer`, `Material Issue`, `Repack`).
- **Commercial & Financial**: Native `Customer`, `Supplier`, `Sales Invoice`, `Purchase Invoice`, `Journal Entry`, `Payment Entry`, and `Accounting Dimension` (`Mine`).
- **Quality & Assets**: Native `Quality Inspection` and `Asset`.

## Optional Ecosystem Extension Points
`veritymine.api.integrations` provides documented hooks for `VerityAI`, `VerityGuard`, `VerityTax`, `VerityPayroll`, and authenticated weighbridge hardware adapters without requiring those apps at runtime.

