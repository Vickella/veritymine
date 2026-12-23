# VerityMine Installation & Upgrade Guide

## Requirements
- Frappe Framework v15 (`>=15.0.0,<16.0.0`)
- ERPNext v15 (`>=15.0.0,<16.0.0`)
- Python 3.10+

## Fresh Installation
```bash
cd ~/frappe-bench
bench get-app https://github.com/Vickella/veritymine.git
bench --site <site-name> install-app veritymine
bench --site <site-name> migrate
bench build --app veritymine
bench --site <site-name> clear-cache
```

## Post-Install Company Setup
1. Open **Mine Company Settings** for your Company.
2. Click **Actions → Auto-Provision Default Accounts & Warehouses** to idempotently create missing mining warehouses and accounts without altering existing Chart of Accounts structures.
3. Open **VerityMine Settings** to enable/disable specific business models and configure operational controls.
4. Open **Mineral** records (e.g., `Gold`) and click **Actions → Activate Standard Mineral Items** to create native ERPNext Items for active minerals.

## Demo Data (Non-Production Sites Only)
1. Enable **Allow Demo Data Generation** in **VerityMine Settings**.
2. Run via bench console:
```python
from veritymine.setup.demo_data import generate_demo_data
generate_demo_data()
```

## Running Automated Tests
```bash
bench --site <test-site> run-tests --app veritymine
```

## Upgrade Procedure
```bash
cd ~/frappe-bench
bench update --apps veritymine --pull
bench --site <site-name> migrate
bench build --app veritymine
bench --site <site-name> clear-cache
```

