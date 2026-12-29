import frappe


def execute():
    """Idempotent follow-up patch for sites that executed consolidate_mine_company_settings prior to 4c1c593."""
    if frappe.db.exists("DocType", "Mine Company Settings"):
        from veritymine.patches.consolidate_mine_company_settings import execute as run_consolidation

        run_consolidation()

    if not frappe.db.exists("DocType", "VerityMine Settings"):
        return

    from veritymine.setup.company_setup import provision_company_setup

    vms = frappe.get_single("VerityMine Settings")
    configured = {r.company: r for r in vms.company_configurations if r.company}
    for comp in frappe.get_all("Company", filters={"is_group": 0}, pluck="name"):
        row = configured.get(comp)
        if not row or not row.default_cost_center:
            provision_company_setup(comp)
