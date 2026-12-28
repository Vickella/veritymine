# Changelog

## [0.2.0] - 2026-12-28
### Added
- **Organisational & Accounting Dimensions**: `Business Unit`, canonical `Mining Resource` (`Resource` dimension), native `Branch` extensions + `provision_branch_warehouses` (Equipment & Chemicals and Gold Storage & Dispatch warehouses), and automatic dimension inheritance/propagation (`veritymine/utils/dimensions.py`).
- **Gold Lifecycle & Processing Controls**: Tank & Boiler simultaneous occupancy validation on `Mineral Processing Log`, forward/backward batch genealogy API (`veritymine/api/traceability.py`), and `Fine Gold Content Pricing` on `Mineral Dispatch`.
- **Gold Market Prices**: `Gold Market Price` DocType (`31.1034768` g/troy oz conversion, `get_latest_gold_prices()`, daily stale-price scheduler).
- **Consolidated Analytics**: `Branch and BU Profitability` and `Resource Profitability and Utilisation` Script Reports.

## [0.1.0] - 2026-12-23
### Added
- Initial commercial release architecture of VerityMine for Frappe v15 & ERPNext v15.
- Master data: `VerityMine Settings`, `Mine Company Settings`, `Mine`, `Mining Claim`, `Mineral`, `Mine Working Area`, `Mining Activity Type`.
- Mining operations: `Mine Production Plan`, `Mine Production Log`, `Weighbridge Ticket`, `Stockpile`, `Mineral Movement`.
- Mineral processing & quality: `Processing Plant`, `Mineral Processing Route`, `Mineral Processing Log`, `Mineral Assay`, `Mineral Reconciliation`.
- Equipment & hire: `Equipment Register`, `Equipment Operation Log`, `Equipment Hire Agreement`, `Equipment Hire Log`.
- Mining support & settlements: `Mining Support Agreement`, `Mineral Custody Receipt`, `Mineral Dispatch`, `Mineral Settlement`.
- Compliance, HSE & diary: `Mining Compliance Record`, `Mining Incident`, `Mine Diary` + Calendar view.
- Reports, Workspace, Number Cards, Print Formats, Company Setup Wizard, Demo Data Generator, and automated test suite.

