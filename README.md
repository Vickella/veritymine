# VerityMine

**Integrated Mining, Mineral Processing, Equipment Hire and Financial Management System for Frappe v15 & ERPNext v15**

- **Publisher:** VerityCore Consultancy (Private) Limited (https://www.veritycore.co.zw)
- **Email:** devs@veritycore.co.zw
- **Initial Release:** v0.1.0
- **Framework / ERP:** Frappe Framework v15 / ERPNext v15
- **License:** Proprietary — All rights reserved.

## Key Capabilities

1. **Multi-Business-Model Architecture**: Independently configurable Own Mining, Equipment & Machinery Hire, Mining Consumables Trading, Contract Mining, Third-Party Mineral Processing, Mineral Procurement & Trading, Mining Support & Recovery Agreements, and Agency Mineral Settlement.
2. **Native ERPNext v15 Integration**: Uses native `Project`, `Item`, `Batch`, `Warehouse`, `Stock Entry`, `Sales Invoice`, `Purchase Invoice`, `Journal Entry`, `Payment Entry`, `Asset`, and `Quality Inspection` without duplicating ledgers.
3. **Strict Ownership & Custody Segregation**: Distinguishes company-owned inventory from third-party mineral custody (`Mineral Custody Receipt`) so non-owned minerals never inflate company assets or cost of sales.
4. **Mineral Settlement & Recovery Engine**: Reconciles agency and principal mineral settlements directly against submitted `Sales Invoice` and `Purchase Invoice` balances via native `Journal Entry` / Payment Ledger Entries with `FOR UPDATE` concurrency locking.
5. **Mine-to-Plant Traceability**: `Mine` → `Mining Claim` / `Project` → `Mine Working Area` → `Mine Production Log` → `Weighbridge Ticket` → `Stockpile` → `Mineral Processing Log` → `Mineral Assay` → `Mineral Reconciliation` → `Mineral Dispatch` → `Mineral Settlement`, with forward/backward batch genealogy (`get_batch_genealogy`).
6. **Multi-Branch Organisational & Dimension Architecture**: Extends native `Branch` alongside `Business Unit`, `Mine`, and canonical `Mining Resource` (`Resource`) Accounting Dimensions compatible with VerityLogistics and VerityHotel.
7. **Gold Market Prices & Fine Gold Content Pricing**: Tracks Fidelity Gold Refinery, LBMA, International Spot, and Manual Approved prices (`31.1034768` g/troy oz conversion) with stale-price alerts and fine-gold pricing on dispatches.

See [docs/installation.md](docs/installation.md), [docs/architecture.md](docs/architecture.md), [docs/accounting_design.md](docs/accounting_design.md), [docs/assumptions_register.md](docs/assumptions_register.md), and [docs/security.md](docs/security.md).

