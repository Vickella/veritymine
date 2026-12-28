# VerityMine DocType Rationalisation Report

VerityMine consolidates mining operations around **ERPNext native ledgers** (`Stock Entry`, `Sales Invoice`, `Purchase Invoice`, `Payment Entry`, `Journal Entry`, `Project`, `Cost Center`, `Asset`, `Branch`) rather than duplicating ERP transactions.

## Core Master & Operational DocTypes
| DocType | Business Purpose | Primary Users | Frequency | Dependencies / Downstream |
|---|---|---|---|---|
| `VerityMine Settings` | Global feature toggles & workspace visibility | Mining Admin | Setup | Controls workspace & feature enforcement |
| `Mine Company Settings` | Company-level accounts & default warehouses | Mining Accountant | Setup | Used by all GL/Stock postings |
| `Business Unit` | Commercial activity Accounting Dimension | Mining Accountant | Setup | Propagated to `GL Entry` |
| `Mining Resource` | Unified Resource Register (`Resource` dimension) | Mine / Plant Manager | Setup / Transfer | Auto-synced from Working Area, Plant, Equipment |
| `Mine` / `Mining Claim` | Mine site & statutory licence tracking | Mine Manager | Setup / Renewal | Scopes working areas, compliance alerts |
| `Mine Working Area` | Shafts, pits, blocks, faces | Mine Manager | Setup | Syncs to `Mining Resource` |
| `Processing Plant` | Tanks, boilers, crushers, roundmills | Plant Manager | Setup | Syncs to `Mining Resource`; tracks occupancy |
| `Equipment Register` | Mining machinery & rental fleet extension | Equipment Manager | Setup | Links native `Asset`; syncs to `Mining Resource` |
| `Mineral` / `Mineral Processing Route` | Mineral attributes & configurable stage routes | Metallurgist / Admin | Setup | Provisions `Item`s & validates processing stages |
| `Stockpile` | Physical ore/WIP storage mapped to `Warehouse` | Stores / Plant | Setup / Daily | Tracks weighted-average grade & ownership |
| `Mine Production Plan` | Shift/period extraction targets | Mine Manager | Weekly / Monthly | Planned vs actual comparison (non-posting) |
| `Mine Production Log` | Daily/shift shaft ore extraction | Shift Supervisor | Daily | Posts `Stock Entry` (Material Receipt) & Batch |
| `Weighbridge Ticket` | Scale weight & moisture evidence | Weighbridge Op | Daily | Prevents duplicate stock recognition |
| `Mineral Processing Log` | Multi-stage Tank/Boiler/Crusher processing | Tank / Boiler Op | Daily | Posts `Stock Entry` (Repack) & Batch Genealogy |
| `Mineral Assay` | Provisional & final lab purity/grade results | Lab Officer | Per Lot | Feeds `Mineral Dispatch` & `Mineral Settlement` |
| `Mineral Reconciliation` | Physical mass & contained-metal balance | Metallurgist | Periodic | Tracks recovery % & variances |
| `Equipment Operation Log` | Internal equipment meter & fuel readings | Operator | Daily | Feeds `Resource Profitability` utilisation |
| `Equipment Hire Agreement` / `Log` | Commercial hire contracts & billable usage | Hire Officer | Per Contract / Daily | Generates native `Sales Invoice` |
| `Mining Support Agreement` | Support limits, custody & recovery priority | Settlement Officer | Per Miner | Links `Customer` + `Supplier` & `Mineral Settlement` |
| `Mineral Custody Receipt` | Non-GL third-party mineral receipt | Receiving Officer | Per Delivery | Segregated from company inventory |
| `Mineral Dispatch` | Gold/mineral release & fine-gold pricing | Dispatch / Sales | Per Sale | Generates native `Sales Invoice` |
| `Mineral Settlement` | Agency & principal recovery/remittance | Settlement Officer | Per Sale | Posts native `Journal Entry` set-offs & payments |
| `Gold Market Price` | Reference Fidelity/LBMA/Spot prices (`31.1034768` g/oz) | Accountant / Admin | Daily | Reference dashboard only (non-revaluing) |
| `Mining Accounting Entry` | IFRS 6 / IAS 2 / IAS 36 / IAS 37 / IFRIC 20 postings | Mining Accountant | Periodic | Posts native `Journal Entry` |
| `Mine Diary` / `Mining Incident` / `Mining Compliance Record` | Operational calendar, HSE & permit tracking | Supervisors / HSE | Daily / Ad-hoc | Scheduled reminders & audit trail |

## Consolidation Summary
- **Zero Parallel Ledgers**: Accounting, stock, invoicing, and payments use native ERPNext documents.
- **Unified Resource Identity**: `Mine Working Area`, `Processing Plant`, and `Equipment Register` remain distinct only for domain-specific fields (geology/claims vs. processing capacity/warehouses vs. asset/meter readings) and automatically sync into the single user-facing `Mining Resource` register.
- **Shared Cost Allocation**: Implemented via `allocate_shared_cost()` posting native `Journal Entry` reclassifications rather than introducing another transaction DocType.
