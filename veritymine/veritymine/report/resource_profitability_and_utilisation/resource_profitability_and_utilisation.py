import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    """Consolidated Resource Utilisation, Capacity & GL Profitability across Shafts, Tanks, Boilers, Crushers & Equipment."""
    filters = filters or {}
    columns = [
        {"label": _("Resource"), "fieldname": "name", "fieldtype": "Link", "options": "Mining Resource", "width": 125},
        {"label": _("Name"), "fieldname": "resource_name", "fieldtype": "Data", "width": 145},
        {"label": _("Type"), "fieldname": "resource_type", "fieldtype": "Data", "width": 95},
        {"label": _("Size / Category"), "fieldname": "capacity_category", "fieldtype": "Data", "width": 100},
        {"label": _("Capacity"), "fieldname": "capacity", "fieldtype": "Float", "width": 85},
        {"label": _("UOM"), "fieldname": "capacity_uom", "fieldtype": "Link", "options": "UOM", "width": 65},
        {"label": _("Branch"), "fieldname": "owning_branch", "fieldtype": "Link", "options": "Branch", "width": 110},
        {"label": _("Business Unit"), "fieldname": "business_unit", "fieldtype": "Link", "options": "Business Unit", "width": 115},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 115},
        {"label": _("Availability"), "fieldname": "availability_status", "fieldtype": "Data", "width": 105},
        {"label": _("Cycles"), "fieldname": "processing_cycles", "fieldtype": "Int", "width": 65},
        {"label": _("Qty Processed / Extracted"), "fieldname": "qty_handled", "fieldtype": "Float", "width": 120},
        {"label": _("Operating Hrs"), "fieldname": "operating_hours", "fieldtype": "Float", "width": 95},
        {"label": _("Direct Income (GL)"), "fieldname": "direct_income", "fieldtype": "Currency", "width": 125},
        {"label": _("Direct Expense (GL)"), "fieldname": "direct_expense", "fieldtype": "Currency", "width": 125},
        {"label": _("Net Contribution (GL)"), "fieldname": "net_contribution", "fieldtype": "Currency", "width": 135},
        {"label": _("Margin (%)"), "fieldname": "margin_pct", "fieldtype": "Percent", "width": 85},
        {"label": _("Rev / Unit"), "fieldname": "rev_per_unit", "fieldtype": "Currency", "width": 100},
        {"label": _("Cost / Unit"), "fieldname": "cost_per_unit", "fieldtype": "Currency", "width": 100},
    ]

    conditions = ["1=1"]
    values = {}
    for f_key in ("company", "owning_branch", "business_unit", "mine", "resource_type", "capacity_category", "operational_status"):
        if filters.get(f_key):
            conditions.append(f"{f_key} = %({f_key})s")
            values[f_key] = filters[f_key]
    if filters.get("resource"):
        conditions.append("name = %(resource)s")
        values["resource"] = filters["resource"]
    if filters.get("min_capacity"):
        conditions.append("IFNULL(capacity, 0) >= %(min_capacity)s")
        values["min_capacity"] = flt(filters["min_capacity"])
    if filters.get("max_capacity"):
        conditions.append("IFNULL(capacity, 0) <= %(max_capacity)s")
        values["max_capacity"] = flt(filters["max_capacity"])

    resources = frappe.db.sql(
        f"""
        SELECT name, resource_name, resource_type, capacity_category, capacity, capacity_uom,
               owning_branch, business_unit, mine, availability_status, source_doctype, source_document
        FROM `tabMining Resource`
        WHERE {" AND ".join(conditions)}
        ORDER BY resource_type ASC, capacity DESC, resource_name ASC
        """,
        values,
        as_dict=True,
    )

    has_res_col = frappe.db.has_column("GL Entry", "resource")
    date_cond = ""
    date_params = []
    if filters.get("from_date") and filters.get("to_date"):
        date_cond = " AND gl.posting_date BETWEEN %s AND %s"
        date_params = [filters["from_date"], filters["to_date"]]

    for r in resources:
        proc_stats = frappe.db.sql(
            """
            SELECT COUNT(*) AS cnt, COALESCE(SUM(total_input_dry_qty), 0) AS qty
            FROM `tabMineral Processing Log`
            WHERE resource = %s AND docstatus = 1
            """,
            (r.name,),
            as_dict=True,
        )[0]
        r.processing_cycles = int(proc_stats.cnt or 0)
        qty_handled = flt(proc_stats.qty)

        if r.resource_type in ("Shaft", "Mining Pit", "Mining Block"):
            prod_stats = frappe.db.sql(
                """
                SELECT COUNT(*) AS cnt, COALESCE(SUM(accepted_quantity), 0) AS qty
                FROM `tabMine Production Log`
                WHERE resource = %s AND docstatus = 1
                """,
                (r.name,),
                as_dict=True,
            )[0]
            r.processing_cycles += int(prod_stats.cnt or 0)
            qty_handled += flt(prod_stats.qty)
        r.qty_handled = flt(qty_handled, 2)

        op_hrs = 0.0
        if r.source_doctype == "Equipment Register" and r.source_document:
            op_hrs = flt(
                frappe.db.sql(
                    "SELECT SUM(operating_units) FROM `tabEquipment Operation Log` WHERE equipment = %s AND docstatus = 1",
                    (r.source_document,),
                )[0][0]
            )
            hire_hrs = flt(
                frappe.db.sql(
                    "SELECT SUM(billable_quantity) FROM `tabEquipment Hire Log` WHERE equipment = %s AND docstatus = 1",
                    (r.source_document,),
                )[0][0]
            )
            op_hrs += hire_hrs
        r.operating_hours = flt(op_hrs, 2)

        if has_res_col:
            gl = frappe.db.sql(
                f"""
                SELECT
                    SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS inc,
                    SUM(CASE WHEN acc.root_type = 'Expense' THEN (gl.debit - gl.credit) ELSE 0 END) AS exp
                FROM `tabGL Entry` gl
                INNER JOIN `tabAccount` acc ON acc.name = gl.account
                WHERE gl.is_cancelled = 0 AND gl.resource = %s {date_cond}
                """,
                tuple([r.name] + date_params),
                as_dict=True,
            )[0]
            r.direct_income = flt(gl.inc, 2)
            r.direct_expense = flt(gl.exp, 2)
        else:
            r.direct_income = 0.0
            r.direct_expense = 0.0
        r.net_contribution = flt(r.direct_income - r.direct_expense, 2)
        r.margin_pct = flt((r.net_contribution / r.direct_income) * 100.0, 1) if r.direct_income else 0.0
        r.rev_per_unit = flt(r.direct_income / r.qty_handled, 2) if r.qty_handled else 0.0
        r.cost_per_unit = flt(r.direct_expense / r.qty_handled, 2) if r.qty_handled else 0.0

    return columns, resources
