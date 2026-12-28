import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    """Consolidated Resource Utilisation & GL Profitability across Shafts, Tanks, Boilers, Crushers & Equipment."""
    filters = filters or {}
    columns = [
        {"label": _("Resource"), "fieldname": "name", "fieldtype": "Link", "options": "Mining Resource", "width": 130},
        {"label": _("Name"), "fieldname": "resource_name", "fieldtype": "Data", "width": 150},
        {"label": _("Type"), "fieldname": "resource_type", "fieldtype": "Data", "width": 100},
        {"label": _("Branch"), "fieldname": "owning_branch", "fieldtype": "Link", "options": "Branch", "width": 120},
        {"label": _("Business Unit"), "fieldname": "business_unit", "fieldtype": "Link", "options": "Business Unit", "width": 120},
        {"label": _("Availability"), "fieldname": "availability_status", "fieldtype": "Data", "width": 110},
        {"label": _("Direct Income (GL)"), "fieldname": "direct_income", "fieldtype": "Currency", "width": 130},
        {"label": _("Direct Expense (GL)"), "fieldname": "direct_expense", "fieldtype": "Currency", "width": 130},
        {"label": _("Net Contribution"), "fieldname": "net_contribution", "fieldtype": "Currency", "width": 130},
    ]

    conditions = ["1=1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("owning_branch"):
        conditions.append("owning_branch = %(owning_branch)s")
        values["owning_branch"] = filters["owning_branch"]

    resources = frappe.db.sql(
        f"""
        SELECT name, resource_name, resource_type, owning_branch, business_unit, availability_status
        FROM `tabMining Resource`
        WHERE {" AND ".join(conditions)}
        ORDER BY resource_type ASC, resource_name ASC
        """,
        values,
        as_dict=True,
    )

    has_res_col = frappe.db.has_column("GL Entry", "resource")
    for r in resources:
        if has_res_col:
            gl = frappe.db.sql(
                """
                SELECT
                    SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS inc,
                    SUM(CASE WHEN acc.root_type = 'Expense' THEN (gl.debit - gl.credit) ELSE 0 END) AS exp
                FROM `tabGL Entry` gl
                INNER JOIN `tabAccount` acc ON acc.name = gl.account
                WHERE gl.is_cancelled = 0 AND gl.resource = %s
                """,
                (r.name,),
                as_dict=True,
            )[0]
            r.direct_income = flt(gl.inc)
            r.direct_expense = flt(gl.exp)
        else:
            r.direct_income = 0.0
            r.direct_expense = 0.0
        r.net_contribution = r.direct_income - r.direct_expense

    return columns, resources
