"""Migrate all Mine Company Settings records into VerityMine Settings.company_configurations and retire obsolete DocType."""

import frappe

PROFILE_FIELDS = (
    "company",
    "default_cost_center",
    "company_currency",
    "is_configured",
    "default_ore_warehouse",
    "default_wip_warehouse",
    "default_finished_mineral_warehouse",
    "default_consumables_warehouse",
    "default_fuel_warehouse",
    "third_party_custody_warehouse",
    "ore_inventory_account",
    "processing_wip_account",
    "finished_mineral_inventory_account",
    "production_cost_clearing_account",
    "mine_production_expense_account",
    "cost_of_mineral_sales_account",
    "mineral_sales_account",
    "equipment_hire_revenue_account",
    "processing_revenue_account",
    "agency_commission_revenue_account",
    "miner_proceeds_payable_account",
    "rental_security_deposit_account",
    "settlement_clearing_account",
    "royalties_payable_account",
    "royalties_expense_account",
    "exploration_accounting_policy",
    "stripping_accounting_policy",
    "inventory_valuation_policy",
    "equipment_lease_classification_policy",
    "notes",
)


def execute():
    if not frappe.db.exists("DocType", "VerityMine Settings"):
        return

    vms = frappe.get_doc("VerityMine Settings")
    existing_companies = {r.company: r for r in (vms.get("company_configurations") or [])}

    if frappe.db.table_exists("tabMine Company Settings"):
        rows = frappe.db.sql("SELECT * FROM `tabMine Company Settings`", as_dict=True)
        for src in rows:
            comp = src.get("company")
            if not comp or not frappe.db.exists("Company", comp):
                continue
            if comp in existing_companies:
                target = existing_companies[comp]
                for fn in PROFILE_FIELDS:
                    if not target.get(fn) and src.get(fn) is not None:
                        target.set(fn, src.get(fn))
            else:
                payload = {fn: src.get(fn) for fn in PROFILE_FIELDS if src.get(fn) is not None}
                vms.append("company_configurations", payload)
        vms.save(ignore_permissions=True)
        frappe.db.commit()

    # Remove obsolete Workspace link if present
    if frappe.db.exists("Workspace", "VerityMine"):
        ws = frappe.get_doc("Workspace", "VerityMine")
        before = len(ws.links)
        ws.links = [l for l in ws.links if l.link_to != "Mine Company Settings"]
        if len(ws.links) != before:
            ws.save(ignore_permissions=True)

    # Retire obsolete Mine Company Settings DocType
    if frappe.db.exists("DocType", "Mine Company Settings"):
        frappe.delete_doc("DocType", "Mine Company Settings", force=1, ignore_permissions=True)

    frappe.clear_cache()
