import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    """P&L by Branch and Business Unit derived directly from native submitted GL Entries."""
    filters = filters or {}
    columns = [
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 150},
        {"label": _("Branch"), "fieldname": "branch", "fieldtype": "Link", "options": "Branch", "width": 140},
        {"label": _("Business Unit"), "fieldname": "business_unit", "fieldtype": "Link", "options": "Business Unit", "width": 140},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
        {"label": _("Income (GL)"), "fieldname": "total_income", "fieldtype": "Currency", "options": "currency", "width": 135},
        {"label": _("Expense (GL)"), "fieldname": "total_expense", "fieldtype": "Currency", "options": "currency", "width": 135},
        {"label": _("Net Profit (GL)"), "fieldname": "net_profit", "fieldtype": "Currency", "options": "currency", "width": 135},
    ]

    if not frappe.db.has_column("GL Entry", "branch") or not frappe.db.has_column("GL Entry", "business_unit"):
        return columns, []

    conditions = ["gl.is_cancelled = 0", "(IFNULL(gl.branch, '') != '' OR IFNULL(gl.business_unit, '') != '')"]
    values = {}
    if filters.get("company"):
        conditions.append("gl.company = %(company)s")
        values["company"] = filters["company"]

    rows = frappe.db.sql(
        f"""
        SELECT
            gl.company,
            COALESCE(NULLIF(gl.branch, ''), 'Unassigned') AS branch,
            COALESCE(NULLIF(gl.business_unit, ''), 'Unassigned') AS business_unit,
            c.default_currency AS currency,
            SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS total_income,
            SUM(CASE WHEN acc.root_type = 'Expense' THEN (gl.debit - gl.credit) ELSE 0 END) AS total_expense
        FROM `tabGL Entry` gl
        INNER JOIN `tabAccount` acc ON acc.name = gl.account
        INNER JOIN `tabCompany` c ON c.name = gl.company
        WHERE {" AND ".join(conditions)}
        GROUP BY gl.company, branch, business_unit, c.default_currency
        ORDER BY gl.company ASC, branch ASC, business_unit ASC
        """,
        values,
        as_dict=True,
    )
    for r in rows:
        r.net_profit = flt(r.total_income) - flt(r.total_expense)
    return columns, rows
