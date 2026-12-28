"""VerityMine Executive & Operational Dashboard API."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate, add_days
from veritymine.veritymine.doctype.gold_market_price.gold_market_price import get_latest_gold_prices


@frappe.whitelist()
def get_dashboard_data(
    company=None,
    branch=None,
    business_unit=None,
    mine=None,
    resource=None,
    from_date=None,
    to_date=None,
):
    """Return Gold Market Prices, GL-backed financials, operational KPIs, resource status, and charts."""
    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_value("Company", {}, "name")

    to_date = to_date or nowdate()
    from_date = from_date or add_days(to_date, -90)

    settings = frappe.get_cached_doc("VerityMine Settings")
    enabled_models = {
        "own_mining": int(settings.get("enable_own_mining") or 0),
        "mineral_processing": int(settings.get("enable_third_party_processing") or settings.get("enable_own_mining") or 0),
        "equipment_hire": int(settings.get("enable_equipment_hire") or 0),
        "consumables_trading": int(settings.get("enable_consumables_trading") or 0),
        "contract_mining": int(settings.get("enable_contract_mining") or 0),
        "third_party_processing": int(settings.get("enable_third_party_processing") or 0),
        "mineral_trading": int(settings.get("enable_mineral_trading") or 0),
        "mining_support_recovery": int(settings.get("enable_mining_support_recovery") or 0),
        "agency_settlement": int(settings.get("enable_agency_settlement") or 0),
    }

    # 1. Gold Market Prices (external market reference — independent of Branch/BU filters)
    gold_prices = get_latest_gold_prices() or []
    gold_history = frappe.get_all(
        "Gold Market Price",
        filters={"approval_status": "Approved"},
        fields=["price_date", "price_source", "price_per_gram", "price_per_troy_oz", "currency"],
        order_by="price_date asc",
        limit=30,
    )

    # 2. GL-backed Financial KPIs
    gl_conds = ["gl.is_cancelled = 0", "gl.posting_date BETWEEN %(from_date)s AND %(to_date)s"]
    gl_vals = {"from_date": from_date, "to_date": to_date}
    if company:
        gl_conds.append("gl.company = %(company)s")
        gl_vals["company"] = company
    if branch and frappe.db.has_column("GL Entry", "branch"):
        gl_conds.append("gl.branch = %(branch)s")
        gl_vals["branch"] = branch
    if business_unit and frappe.db.has_column("GL Entry", "business_unit"):
        gl_conds.append("gl.business_unit = %(business_unit)s")
        gl_vals["business_unit"] = business_unit
    if mine and frappe.db.has_column("GL Entry", "mine"):
        gl_conds.append("gl.mine = %(mine)s")
        gl_vals["mine"] = mine
    if resource and frappe.db.has_column("GL Entry", "resource"):
        gl_conds.append("gl.resource = %(resource)s")
        gl_vals["resource"] = resource

    gl_where = " AND ".join(gl_conds)
    totals = frappe.db.sql(
        f"""
        SELECT
            SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS total_revenue,
            SUM(CASE WHEN acc.root_type = 'Expense' THEN (gl.debit - gl.credit) ELSE 0 END) AS total_expenses
        FROM `tabGL Entry` gl
        INNER JOIN `tabAccount` acc ON acc.name = gl.account
        WHERE {gl_where}
        """,
        gl_vals,
        as_dict=True,
    )[0]

    total_rev = flt(totals.total_revenue)
    total_exp = flt(totals.total_expenses)

    # Account-level breakdown if Mine Company Settings configured
    comp_cfg = frappe.db.get_value(
        "Mine Company Settings",
        company,
        ["mineral_sales_account", "equipment_hire_revenue_account", "processing_revenue_account", "miner_proceeds_payable_account"],
        as_dict=True,
    ) if company and frappe.db.exists("Mine Company Settings", company) else frappe._dict()

    def _acc_net(acc_name, root="Income"):
        if not acc_name:
            return 0.0
        expr = "(gl.credit - gl.debit)" if root == "Income" else "(gl.debit - gl.credit)"
        return flt(
            frappe.db.sql(
                f"SELECT SUM({expr}) FROM `tabGL Entry` gl WHERE {gl_where} AND gl.account = %(acc)s",
                {**gl_vals, "acc": acc_name},
            )[0][0]
        )

    si_conds = ["docstatus = 1", "outstanding_amount > 0"]
    si_vals = {}
    if company:
        si_conds.append("company = %(company)s")
        si_vals["company"] = company
    if branch and frappe.db.has_column("Sales Invoice", "branch"):
        si_conds.append("branch = %(branch)s")
        si_vals["branch"] = branch
    outstanding_ar = flt(
        frappe.db.sql(f"SELECT SUM(outstanding_amount) FROM `tabSales Invoice` WHERE {' AND '.join(si_conds)}", si_vals)[0][0]
    )

    miner_payables = 0.0
    if comp_cfg.get("miner_proceeds_payable_account"):
        miner_payables = flt(
            frappe.db.sql(
                "SELECT SUM(credit - debit) FROM `tabGL Entry` WHERE is_cancelled = 0 AND company = %s AND account = %s",
                (company, comp_cfg.miner_proceeds_payable_account),
            )[0][0]
        )

    # 3. Operational & Resource KPIs
    mine_filters = {"mining_status": "Active"}
    if company:
        mine_filters["company"] = company
    if branch:
        mine_filters["branch"] = branch
    if mine:
        mine_filters["name"] = mine
    active_mines = frappe.db.count("Mine", mine_filters)

    res_conds = ["1=1"]
    res_vals = {}
    if company:
        res_conds.append("company = %(company)s")
        res_vals["company"] = company
    if branch:
        res_conds.append("owning_branch = %(branch)s")
        res_vals["branch"] = branch
    if mine:
        res_conds.append("mine = %(mine)s")
        res_vals["mine"] = mine
    res_where = " AND ".join(res_conds)

    active_shafts = frappe.db.sql(f"SELECT COUNT(*) FROM `tabMining Resource` WHERE {res_where} AND resource_type = 'Shaft' AND operational_status = 'Active'", res_vals)[0][0]
    avail_tanks = frappe.db.sql(f"SELECT COUNT(*) FROM `tabMining Resource` WHERE {res_where} AND resource_type = 'Tank' AND availability_status = 'Available'", res_vals)[0][0]
    occ_tanks = frappe.db.sql(f"SELECT COUNT(*) FROM `tabMining Resource` WHERE {res_where} AND resource_type = 'Tank' AND availability_status = 'Occupied / Processing'", res_vals)[0][0]
    active_boilers = frappe.db.sql(f"SELECT COUNT(*) FROM `tabMining Resource` WHERE {res_where} AND resource_type = 'Boiler' AND operational_status = 'Active'", res_vals)[0][0]
    maint_res = frappe.db.sql(f"SELECT COUNT(*) FROM `tabMining Resource` WHERE {res_where} AND availability_status = 'Under Maintenance'", res_vals)[0][0]

    prod_conds = ["docstatus = 1", "production_date BETWEEN %(from_date)s AND %(to_date)s"]
    prod_vals = {"from_date": from_date, "to_date": to_date}
    if company:
        prod_conds.append("company = %(company)s")
        prod_vals["company"] = company
    if branch and frappe.db.has_column("Mine Production Log", "branch"):
        prod_conds.append("branch = %(branch)s")
        prod_vals["branch"] = branch
    if mine:
        prod_conds.append("mine = %(mine)s")
        prod_vals["mine"] = mine
    ore_extracted = flt(
        frappe.db.sql(f"SELECT SUM(accepted_quantity) FROM `tabMine Production Log` WHERE {' AND '.join(prod_conds)}", prod_vals)[0][0]
    )

    proc_conds = ["docstatus = 1", "processing_date BETWEEN %(from_date)s AND %(to_date)s"]
    proc_vals = {"from_date": from_date, "to_date": to_date}
    if company:
        proc_conds.append("company = %(company)s")
        proc_vals["company"] = company
    if branch and frappe.db.has_column("Mineral Processing Log", "branch"):
        proc_conds.append("branch = %(branch)s")
        proc_vals["branch"] = branch
    if mine:
        proc_conds.append("mine = %(mine)s")
        proc_vals["mine"] = mine
    proc_row = frappe.db.sql(
        f"SELECT SUM(total_input_dry_qty) AS inp, SUM(total_output_qty) AS outp FROM `tabMineral Processing Log` WHERE {' AND '.join(proc_conds)}",
        proc_vals,
        as_dict=True,
    )[0]

    disp_conds = ["docstatus = 1", "dispatch_date BETWEEN %(from_date)s AND %(to_date)s"]
    if company:
        disp_conds.append("company = %(company)s")
    gold_dispatched = flt(
        frappe.db.sql(f"SELECT SUM(dispatch_quantity) FROM `tabMineral Dispatch` WHERE {' AND '.join(disp_conds)}", {"company": company, "from_date": from_date, "to_date": to_date})[0][0]
    )
    equip_on_hire = frappe.db.count("Equipment Hire Agreement", {"company": company, "status": "Active"} if company else {"status": "Active"})

    # 4. Analytical Charts
    branch_chart = []
    if frappe.db.has_column("GL Entry", "branch"):
        branch_chart = frappe.db.sql(
            f"""
            SELECT IFNULL(NULLIF(gl.branch, ''), 'Unallocated') AS label,
                   SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS income,
                   SUM(CASE WHEN acc.root_type = 'Expense' THEN (gl.debit - gl.credit) ELSE 0 END) AS expense
            FROM `tabGL Entry` gl
            INNER JOIN `tabAccount` acc ON acc.name = gl.account
            WHERE {gl_where}
            GROUP BY IFNULL(NULLIF(gl.branch, ''), 'Unallocated')
            """,
            gl_vals,
            as_dict=True,
        )

    bu_chart = []
    if frappe.db.has_column("GL Entry", "business_unit"):
        bu_chart = frappe.db.sql(
            f"""
            SELECT IFNULL(NULLIF(gl.business_unit, ''), 'Unallocated') AS label,
                   SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS income
            FROM `tabGL Entry` gl
            INNER JOIN `tabAccount` acc ON acc.name = gl.account
            WHERE {gl_where}
            GROUP BY IFNULL(NULLIF(gl.business_unit, ''), 'Unallocated')
            """,
            gl_vals,
            as_dict=True,
        )

    return {
        "company": company,
        "currency": frappe.get_cached_value("Company", company, "default_currency") if company else "USD",
        "from_date": from_date,
        "to_date": to_date,
        "enabled_models": enabled_models,
        "gold_prices": gold_prices,
        "gold_history": gold_history,
        "financials": {
            "gold_sales_revenue": _acc_net(comp_cfg.get("mineral_sales_account")),
            "equipment_hire_revenue": _acc_net(comp_cfg.get("equipment_hire_revenue_account")),
            "processing_revenue": _acc_net(comp_cfg.get("processing_revenue_account")),
            "total_revenue": total_rev,
            "operating_expenses": total_exp,
            "operating_profit": total_rev - total_exp,
            "outstanding_receivables": outstanding_ar,
            "outstanding_miner_payables": miner_payables,
        },
        "operations": {
            "active_mines": active_mines,
            "active_shafts": active_shafts,
            "ore_extracted": ore_extracted,
            "ore_processed": flt(proc_row.inp),
            "gold_recovered": flt(proc_row.outp),
            "gold_dispatched": gold_dispatched,
            "available_tanks": avail_tanks,
            "occupied_tanks": occ_tanks,
            "active_boilers": active_boilers,
            "equipment_on_hire": equip_on_hire,
            "under_maintenance": maint_res,
        },
        "charts": {
            "branch_profitability": branch_chart,
            "bu_revenue": bu_chart,
        },
    }
