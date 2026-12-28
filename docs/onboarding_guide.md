# VerityMine Client Onboarding Guide

## Guided Onboarding Sequence
1. **Company Configuration**: Confirm legal `Company`, base currency (`USD`), and fiscal year in ERPNext.
2. **Business Activity Selection**: Open `VerityMine Settings` and enable only applicable business models (Own Mining, Mineral Processing, Equipment Hire, Consumables Trading, Mining Support, Mineral Trading, Agency Settlement).
3. **Branch Registration**: Import or create native `Branch` records (`docs/templates/branches_template.csv`) with Branch Code and Company.
4. **Business Unit Configuration**: Verify seeded `Business Unit` records (`Mining`, `Mining Supplies`, `Equipment Hire`, `Mineral Processing`, `Administration`).
5. **Accounting Dimensions**: Confirm `Branch`, `Business Unit`, `Mine`, and `Mining Resource` (`Resource`) are active in `Accounting Dimension`.
6. **Chart of Accounts & Company Setup**: Open `Mine Company Settings` for the company and run **Setup Company Accounts & Warehouses** (reviewing created accounts before go-live).
7. **Branch Warehouse Provisioning**: Run `provision_branch_warehouses(branch)` for each operational branch to create `<Branch> Equipment and Chemicals` and `<Branch> Gold Storage and Dispatch`.
8. **Mines, Shafts & Resources**: Import `Mine`, `Mine Working Area` (`docs/templates/mines_and_shafts_template.csv`), `Processing Plant` (Tanks, Boilers, Crushers, Roundmills), and `Equipment Register` (`docs/templates/resources_template.csv`) — each automatically syncs to the unified `Mining Resource` register.
9. **Minerals & Processing Routes**: Activate required `Mineral`s (`Gold`, etc.) to provision ERPNext Items and configure `Mineral Processing Route` stages.
10. **Counterparties, Opening Stock & Balances**: Import `Customer`/`Supplier` (linking dual-role miners), post opening stock via `Stock Reconciliation` (`docs/templates/opening_stock_template.csv`), and import `Mining Support Agreement`s (`docs/templates/mining_support_agreements_template.csv`).
11. **Users & Role Matrix**: Assign individual roles per `docs/permission_matrix.md` and verify workspace visibility.

## Required vs. Optional Data
- **Required for All Mining Companies**: Company, Branches, Business Units, Chart of Accounts, Warehouses, Users/Roles.
- **Required per Enabled Business Model**: Shafts & Routes (Own Mining / Processing), Equipment Register & Hire Rates (Equipment Hire), Mining Support Agreements (Support & Recovery), Gold Market Price manual/feed entries (Gold Sales).
- **Client-Specific Information Not Preloaded**: Confirmed branch names, opening stock quantities, customer/supplier balances, and statutory royalty rates.
