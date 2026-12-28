import frappe
from frappe import _
from veritymine.utils.security import require_roles


@frappe.whitelist()
def provision_company_setup(company):
    """Idempotently create or link missing VerityMine warehouses and accounts for a company.

    Never overwrites existing Chart of Accounts structures.
    """
    require_roles(["Mining Administrator", "Mining Accountant"], _("provisioning company mining setup"))
    if not frappe.db.exists("Company", company):
        frappe.throw(_("Company {0} does not exist.").format(company))

    abbr = frappe.get_cached_value("Company", company, "abbr")
    currency = frappe.get_cached_value("Company", company, "default_currency")

    settings_name = frappe.db.get_value("Mine Company Settings", {"company": company}, "name")
    if settings_name:
        settings = frappe.get_doc("Mine Company Settings", settings_name)
    else:
        settings = frappe.new_doc("Mine Company Settings")
        settings.company = company

    # 1. Default Cost Center
    if not settings.default_cost_center:
        settings.default_cost_center = frappe.get_cached_value("Company", company, "cost_center")

    # 2. Mining Warehouses
    wh_specs = [
        ("default_ore_warehouse", "Ore Stockpiles", 0),
        ("default_wip_warehouse", "Mineral Processing WIP", 0),
        ("default_finished_mineral_warehouse", "Finished Minerals", 0),
        ("default_consumables_warehouse", "Mining Consumables", 0),
        ("default_fuel_warehouse", "Mining Fuel Store", 0),
        ("third_party_custody_warehouse", "Third-Party Mineral Custody", 1),
    ]
    parent_wh = frappe.db.get_value(
        "Warehouse", {"company": company, "is_group": 1}, "name"
    )
    for field, wh_label, is_custody in wh_specs:
        if not settings.get(field):
            wh_name = f"{wh_label} - {abbr}"
            if not frappe.db.exists("Warehouse", wh_name):
                wh = frappe.new_doc("Warehouse")
                wh.warehouse_name = wh_label
                wh.company = company
                wh.parent_warehouse = parent_wh
                if frappe.db.has_column("Warehouse", "custom_is_mining_warehouse"):
                    wh.custom_is_mining_warehouse = 1
                    wh.custom_is_custody_warehouse = is_custody
                wh.insert(ignore_permissions=True)
                wh_name = wh.name
            settings.set(field, wh_name)

    # 3. Accounts (locate existing root/parent groups safely without altering existing COA)
    acc_specs = [
        ("ore_inventory_account", "Extracted Ore Inventory", "Asset", "Stock", ["Stock Assets", "Current Assets"]),
        ("processing_wip_account", "Mineral Processing WIP", "Asset", "Stock", ["Stock Assets", "Current Assets"]),
        ("finished_mineral_inventory_account", "Finished Mineral Inventory", "Asset", "Stock", ["Stock Assets", "Current Assets"]),
        ("production_cost_clearing_account", "Production Cost Clearing", "Liability", "", ["Current Liabilities", "Stock Liabilities"]),
        ("mine_production_expense_account", "Mine Production Expenses", "Expense", "Direct Expense", ["Direct Expenses", "Expenses"]),
        ("cost_of_mineral_sales_account", "Cost of Mineral Sales", "Expense", "Cost of Goods Sold", ["Cost of Goods Sold", "Direct Expenses", "Expenses"]),
        ("mineral_sales_account", "Mineral Sales", "Income", "Income Account", ["Direct Income", "Income"]),
        ("equipment_hire_revenue_account", "Equipment Hire Revenue", "Income", "Income Account", ["Direct Income", "Income"]),
        ("processing_revenue_account", "Mineral Processing Revenue", "Income", "Income Account", ["Direct Income", "Income"]),
        ("agency_commission_revenue_account", "Agency Commission Revenue", "Income", "Income Account", ["Direct Income", "Income"]),
        ("miner_proceeds_payable_account", "Miner Proceeds Payable", "Liability", "", ["Current Liabilities", "Accounts Payable"]),
        ("rental_security_deposit_account", "Rental Security Deposits", "Liability", "", ["Current Liabilities"]),
        ("settlement_clearing_account", "Mineral Settlement Clearing", "Liability", "", ["Current Liabilities"]),
        ("royalties_payable_account", "Royalties Payable", "Liability", "", ["Current Liabilities", "Duties and Taxes"]),
        ("royalties_expense_account", "Royalties and Levies", "Expense", "Direct Expense", ["Direct Expenses", "Expenses"]),
    ]

    for field, acc_label, root_type, account_type, parent_candidates in acc_specs:
        if not settings.get(field):
            acc_name = _get_or_create_account(
                company, abbr, currency, acc_label, root_type, account_type, parent_candidates
            )
            if acc_name:
                settings.set(field, acc_name)

    settings.is_configured = 1
    settings.save(ignore_permissions=True)
    return settings.name


@frappe.whitelist()
def provision_branch_warehouses(branch_name):
    """Create the two primary branch operational warehouses:
    1. <Branch> Equipment and Chemicals
    2. <Branch> Gold Storage and Dispatch
    """
    require_roles(["Mining Administrator", "Mine Manager"], _("provisioning branch warehouses"))
    branch = frappe.get_doc("Branch", branch_name)
    company = getattr(branch, "custom_company", None) or frappe.db.get_value("Company", {}, "name")
    if not company:
        frappe.throw(_("Company is required on Branch {0} to provision warehouses.").format(branch_name))
    abbr = frappe.get_cached_value("Company", company, "abbr")
    parent_wh = frappe.db.get_value("Warehouse", {"company": company, "is_group": 1}, "name")

    specs = [
        ("custom_equipment_chemicals_warehouse", f"{branch.name} Equipment and Chemicals"),
        ("custom_gold_storage_warehouse", f"{branch.name} Gold Storage and Dispatch"),
    ]
    created = {}
    for field, label in specs:
        existing = branch.get(field)
        if existing and frappe.db.exists("Warehouse", existing):
            created[field] = existing
            continue
        wh_name = f"{label} - {abbr}"
        if not frappe.db.exists("Warehouse", wh_name):
            wh = frappe.new_doc("Warehouse")
            wh.warehouse_name = label
            wh.company = company
            wh.parent_warehouse = parent_wh
            if frappe.db.has_column("Warehouse", "custom_is_mining_warehouse"):
                wh.custom_is_mining_warehouse = 1
            wh.insert(ignore_permissions=True)
            wh_name = wh.name
        branch.db_set(field, wh_name)
        created[field] = wh_name
    return created


def _get_or_create_account(company, abbr, currency, account_name, root_type, account_type, parent_candidates):
    full_name = f"{account_name} - {abbr}"
    if frappe.db.exists("Account", full_name):
        return full_name

    # Also check by account_name + company
    existing = frappe.db.get_value(
        "Account", {"company": company, "account_name": account_name, "is_group": 0}, "name"
    )
    if existing:
        return existing

    # If this is a child company, ERPNext requires accounts to be added on the root ancestor company
    target_company = company
    parent_company = frappe.get_cached_value("Company", company, "parent_company")
    if parent_company:
        from frappe.utils.nestedset import get_ancestors_of
        ancestors = get_ancestors_of("Company", company)
        if ancestors:
            target_company = ancestors[-1]

    target_abbr = frappe.get_cached_value("Company", target_company, "abbr")
    target_currency = frappe.get_cached_value("Company", target_company, "default_currency") or currency

    parent_account = None
    for candidate in parent_candidates:
        parent_account = frappe.db.get_value(
            "Account",
            {"company": target_company, "account_name": candidate, "is_group": 1, "root_type": root_type},
            "name",
        )
        if parent_account:
            break
    if not parent_account:
        parent_account = frappe.db.get_value(
            "Account",
            {"company": target_company, "is_group": 1, "root_type": root_type},
            "name",
        )
    if not parent_account:
        return None

    target_full_name = f"{account_name} - {target_abbr}"
    if not frappe.db.exists("Account", target_full_name):
        acc = frappe.new_doc("Account")
        acc.account_name = account_name
        acc.parent_account = parent_account
        acc.company = target_company
        acc.root_type = root_type
        if account_type:
            acc.account_type = account_type
        acc.account_currency = target_currency
        acc.insert(ignore_permissions=True)

    # Return the account for the requested company (synced from root if child company)
    child_acc = (
        full_name
        if frappe.db.exists("Account", full_name)
        else frappe.db.get_value("Account", {"company": company, "account_name": account_name, "is_group": 0}, "name")
    )
    if child_acc:
        if currency and frappe.db.get_value("Account", child_acc, "account_currency") != currency:
            frappe.db.set_value("Account", child_acc, "account_currency", currency)
        return child_acc
    return target_full_name

