# VerityMine Accounting Design

## Core Principles
1. **ERPNext is the Authoritative Ledger**: VerityMine never maintains a separate General Ledger, Stock Ledger, or editable party balance.
2. **Ownership vs. Custody Segregation**:
   - Company-owned ore production posts native `Stock Entry` (`Material Receipt`) into company-owned warehouses.
   - Third-party minerals received via `Mineral Custody Receipt` update non-GL custody balances only and never create Stock Ledger or GL entries.
3. **Mineral Settlement & Recovery Engine**:
   - **Agency Mineral Sale**: Proceeds received are credited to `Miner Proceeds Payable` (Liability), not company sales revenue. Approved recoveries debit `Miner Proceeds Payable` and credit `Accounts Receivable` with `party_type="Customer"` and `reference_type="Sales Invoice"`, natively reducing `Sales Invoice.outstanding_amount` via Payment Ledger Entries. Net residual proceeds are remitted from `Miner Proceeds Payable` to Bank.
   - **Principal Mineral Purchase / Mineral Transfer in Settlement**: Set-off Journal Entry debits `Accounts Payable` (`reference_type="Purchase Invoice"`) and credits `Accounts Receivable` (`reference_type="Sales Invoice"`), preserving full party ledger reconciliation without fictitious cash movements.
4. **Equipment Hire**: Invoicing generates native `Sales Invoice`s and never derecognises native `Asset` records.
5. **Reversal & Audit Trail**: Cancelling a `Mineral Settlement` cancels its linked `Journal Entry` records and restores `Sales Invoice.outstanding_amount`.
6. **Dimension Propagation**: `Branch`, `Business Unit`, `Mine`, and `Mining Resource` (`Resource`) are inherited from mines, working areas, plants, equipment, and agreements and propagated onto generated `Stock Entry`, `Sales Invoice`, and `Journal Entry` lines for GL-backed `Branch and BU Profitability` and `Resource Profitability and Utilisation` reporting.
7. **Gold Market Price Separation**: `Gold Market Price` snapshots are reference benchmarks only and never retroactively revalue submitted inventory or completed settlements.

