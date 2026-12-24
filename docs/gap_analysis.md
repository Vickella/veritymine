# VerityMine Phase II — Master Specification Gap Analysis & Coverage Register

**Baseline Commit:** `3a37979` (`main`)  
**Target Framework:** Frappe Framework `v15.111.1` / ERPNext `v15.111.0`

## Classification Legend
- **Implemented and verified**: Code exists, workflow is end-to-end functional, and covered by passing automated/live tests.
- **Implemented but not sufficiently tested**: Code exists, needs deeper edge-case, negative, or accounting reconciliation tests.
- **Partially implemented**: Core DocType/scaffold exists, but key workflow automation, costing, accounting, or UI elements are missing.
- **Not implemented**: Missing in baseline `3a37979` and scheduled for Phase II implementation.
- **Dependent on client-specific configuration**: Configurable framework provided; final parameters depend on prospective client sign-off.

## Coverage Matrix

| Section | Area / Requirement | Baseline Status (`3a37979`) | Phase II Resolution |
|---|---|---|---|
| 1–3 | Commercial multi-business-model architecture | Implemented and verified | Retain all 8 configurable models in `VerityMine Settings` |
| 5 | Idempotent install, roles, custom fields, workspace profile | Implemented and verified | Add Role Profiles & native DocPerm links so `Buying`, `Selling`, `Manufacturing`, `Assets`, `Projects` appear for mining roles |
| 7–11 | Mine hierarchy, claims, 19 minerals, working areas, Project extension | Implemented and verified | Add `Production by Shaft` report & deeper hierarchy tests |
| 12–14 | Production log, weighbridge, stockpiles, weighted grade blending | Implemented and verified | Add `Stockpile Balances` report & E2E valuation verification |
| 15–16 | Configurable multi-stage processing routes & cumulative costing | Partially implemented | Add `Processing Resource Cost` child table, cumulative `additional_costs` on `Stock Entry` (`Repack`), `Processing Stage Costing` report |
| 17–18 | Assays & mineral content reconciliation | Implemented and verified | Add `Mineral Assay Report` & `Mineral Recovery Analysis` |
| 19–20 | Equipment register, operation logs, hire agreements, invoicing | Partially implemented | Add deposit accounting JE (`Rental Security Deposits`), handover/return inspection workflow & print formats, `Unbilled Equipment Hire` & `Equipment Hire Profitability` reports |
| 21 | Mining consumables (internal issue, cash, credit, deferred) | Implemented but not sufficiently tested | Add explicit E2E tests for cash/credit/deferred consumables & COGS |
| 22–26 | Mining support agreements, custody, procurement, dispatch | Partially implemented | Add `Mineral Dispatch` native `Delivery Note` / `Sales Invoice` creation for own sales, `Outstanding Support Charges` & `Miner Account Statement` reports |
| 27–29 | Mineral Settlement & Recovery Engine (Scenarios A–D) | Implemented and verified (C & partial); Partially tested (B, D, multi-currency) | Add E2E tests for Scenario B (Principal Purchase Set-Off), Scenario D (Transfer in Settlement), multi-currency FX, concurrency, permissions |
| 30–32 | Production costing & IFRS/IAS accounting policy workflows | Partially implemented | Add `Mining Accounting Entry` (IFRS 6 exploration, IFRIC 20 stripping, IAS 2 NRV write-down, IAS 37/IFRIC 1 rehabilitation register & approved journals) |
| 33 | Fuel accountability | Partially implemented | Add `Fuel Consumption` report & fuel variance tracking |
| 34–36 | Regulatory compliance, HSE incidents, Mine Diary & Calendar | Implemented but not sufficiently tested | Add `Mining Compliance and Expiry Register` & diary/calendar tests |
| 37–39 | Reports, adaptive VerityMine dashboard & workspace | Partially implemented | Add priority reports, live `Number Card`s, `Dashboard Chart`s, balanced 3-column adaptive workspace |
| 40–44 | UI/UX, roles, security, multi-currency, print formats | Partially implemented | Add missing 7 print formats + Playwright/CDP visual audit |
| 46 | Non-production demo dataset | Partially implemented | Expand `demo_data.py` with multi-mine, shafts, plants, fleet, consumables, third-party miners & full transactions |
| 48–50 | Automated tests, security scan, Git main parity | Implemented (10 tests) | Expand to 20+ tests, run security scan, push verified `main` |
