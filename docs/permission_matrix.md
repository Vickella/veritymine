# VerityMine Role & Permission Matrix

| Role | Primary Scope | Read / Create / Submit Highlights |
|---|---|---|
| `Mining Administrator` | Full VerityMine configuration & master setup | Full access to Settings, Mines, Resources, Business Units, Reports |
| `Mine Manager` | Mine, Branch & Production oversight | Read/Write/Submit Production, Processing, Reconciliation, Reports (`report=1`) |
| `Mining Supervisor` | Daily shaft & shift operations | Create/Submit `Mine Production Log`, `Mine Diary`, `Mining Incident` |
| `Processing Plant Manager` | Tanks, Boilers, Crushers & Routes | Manage `Processing Plant`, `Mineral Processing Route`, `Mineral Processing Log` |
| `Equipment Manager` | Fleet, Maintenance & Operation Logs | Manage `Equipment Register`, `Equipment Operation Log`, native `Asset` |
| `Equipment Hire Officer` | Commercial Hire Agreements & Billing | Manage `Equipment Hire Agreement`, `Equipment Hire Log`, `Sales Invoice` |
| `Stores Officer` | Warehouses, Chemicals & Fuel Issues | Manage `Item`, `Warehouse`, `Stock Entry`, `Stockpile` |
| `Mining Sales Officer` | Gold & Mineral Sales, Customers | Manage `Customer`, `Mineral Dispatch`, `Sales Invoice` |
| `Settlement Officer` | Support Agreements & Miner Settlements | Manage `Mining Support Agreement`, `Mineral Custody Receipt`, `Mineral Settlement` |
| `Mining Accountant` | GL, Costing, Allocations & IFRS Entries | Manage `Mine Company Settings`, `Mining Accounting Entry`, `allocate_shared_cost`, Reports (`report=1`) |
| `Mining Viewer` | Read-only management & audit visibility | Read & Report (`report=1`) only; zero create/write/submit/allocate authority |
