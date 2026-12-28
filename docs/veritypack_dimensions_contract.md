# VerityPack Shared Organisational & Accounting Dimensions Contract

VerityMine, VerityLogistics, and VerityHotel are designed to coexist within the same ERPNext v15 site and Company without duplicate masters or conflicting custom fields.

## 1. Shared Accounting Dimensions

| Dimension | Document Type | Fieldname on Ledger / Transactions | Owner App | Notes |
|---|---|---|---|---|
| **Company** | `Company` | `company` | ERPNext Core | Legal reporting entity. |
| **Branch** | `Branch` | `branch` | ERPNext Core (`hrms`/`erpnext`) | Operational/geographic division. Extended non-destructively with `custom_*` fields in VerityMine; referenced via `branch` Link in VerityLogistics. |
| **Business Unit** | `Business Unit` | `business_unit` | VerityMine (shared) | Commercial activity (`Mining`, `Mining Supplies`, `Equipment Hire`, `Mineral Processing`, `Logistics`, `Lodge`, `Restaurant`, `Administration`). |
| **Cost Center** | `Cost Center` | `cost_center` | ERPNext Core | Financial responsibility & budget control. |
| **Project** | `Project` | `project` | ERPNext Core | Specific contracts, development projects, or assignments. |
| **Mine** | `Mine` | `mine` | VerityMine | Mining-specific operation. Optional on non-mining transactions. |
| **Resource** | `Mining Resource` | `resource` | VerityMine | Canonical operational resource (`Shaft`, `Tank`, `Boiler`, `Crusher`, `Roundmill`, `Equipment`). Optional on non-mining transactions. |

## 2. Rules for Ecosystem Compatibility
1. **Standalone Resilience**: VerityMine does not require `veritylogistics` or `verityhotel` at runtime.
2. **Non-Conflicting Custom Fields**: All VerityMine extensions on native `Branch` use `custom_*` prefixes (`custom_branch_code`, `custom_company`, `custom_equipment_chemicals_warehouse`, `custom_gold_storage_warehouse`).
3. **Line-Level Dimension Preservation**: `propagate_native_mining_dimensions` (`veritymine/utils/dimensions.py`) resolves `resource` → `(mine, branch, business_unit)` per child row first before falling back to document header values, enabling multi-resource and multi-branch invoices in a single transaction.
4. **Historical Integrity**: Accounting Dimensions stored on submitted `GL Entry`, `Stock Entry`, `Sales Invoice`, and `Purchase Invoice` rows are immutable snapshots and are never recalculated when a resource is later reassigned to another branch.
