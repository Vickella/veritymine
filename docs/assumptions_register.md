# VerityMine Assumptions & Configuration Register

This register tracks matters requiring client-specific operational or statutory validation before production go-live:

| ID | Area | Preliminary Default | Client Validation Required |
|---|---|---|---|
| VM-ASM-01 | Mineral Types & UOMs | 19 reference minerals (`Gold`, `Chrome`, `Lithium`, etc.); `Tonne` ore, `Gram` final Au | Confirm exact active minerals, UOMs, and product classifications |
| VM-ASM-02 | Processing Routes | Configurable `Mineral Processing Route` stages | Define client-specific plant stages, expected recoveries, and WIP rules |
| VM-ASM-03 | Weighbridge Integration | Manual entry + `receive_weighbridge_reading` adapter | Confirm scale hardware protocol and authentication mechanism |
| VM-ASM-04 | Exploration & Stripping (IFRS 6 / IFRIC 20) | Configurable policy in `Mine Company Settings` | Confirm entity-specific accounting policy with external auditors |
| VM-ASM-05 | Equipment Hire IFRS 16 | Configurable lease classification on `Equipment Hire Agreement` | Validate operating vs finance lease criteria per contract template |
| VM-ASM-06 | Statutory Royalties & Returns | Effective-dated `Mining Compliance Record` (no hardcoded rates) | Confirm current ZIMRA / Ministry of Mines / MMCZ / EMA rates and schedules |
| VM-ASM-07 | Settlement Recovery Priority | Configurable `Support Recovery Priority` table | Confirm contractual deduction order and agency commission rates |

