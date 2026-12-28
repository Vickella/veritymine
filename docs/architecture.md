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

## Organisational Structure & Accounting Dimensions (Phase III)
- **Company**: Native ERPNext `Company` (legal reporting entity).
- **Branch**: Native `Branch` extended with branch code, company, physical location, manager, default cost center, operational status, and paired operational warehouses (`<Branch> Equipment and Chemicals` and `<Branch> Gold Storage and Dispatch`).
- **Business Unit**: `Business Unit` DocType (`Mining`, `Mining Supplies`, `Equipment Hire`, `Mineral Processing`, `Administration`), registered as an Accounting Dimension.
- **Mining Resource (`Resource`)**: Canonical `Mining Resource` DocType unifying `Mine Working Area` (Shafts/Pits), `Processing Plant` (Tanks/Boilers/Crushers/Roundmills), and `Equipment Register` via `sync_canonical_resource()`, registered as an Accounting Dimension (`Resource`).
- **Shared Contract**: Compatible with `VerityLogistics` and `VerityHotel` via shared `Branch`, `Business Unit`, `Mine`, and `Mining Resource` Accounting Dimensions, while remaining standalone when sibling apps are not installed.

