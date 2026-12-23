import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    """Derive mine-level income, direct/indirect costs, and net profitability from native GL Entries."""
    filters = filters or {}
    columns = [
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 160},
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 150},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
        {"label": _("Total Income (GL)"), "fieldname": "total_income", "fieldtype": "Currency", "options": "currency", "width": 140},
        {"label": _("Total Expenses (GL)"), "fieldname": "total_expense", "fieldtype": "Currency", "options": "currency", "width": 140},
        {"label": _("Net Mine Margin"), "fieldname": "net_margin", "fieldtype": "Currency", "options": "currency", "width": 140},
        {"label": _("Accepted Ore (t)"), "fieldname": "ore_extracted", "fieldtype": "Float", "width": 120},
        {"label": _("Cost per Tonne"), "fieldname": "cost_per_tonne", "fieldtype": "Currency", "options": "currency", "width": 120},
    ]

    if not frappe.db.has_column("GL Entry", "mine"):
        return columns, []

    conditions = ["gl.is_cancelled = 0", "IFNULL(gl.mine, '') != ''"]
    values = {}
    if filters.get("company"):
        conditions.append("gl.company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("from_date"):
        conditions.append("gl.posting_date >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("gl.posting_date <= %(to_date)s")
        values["to_date"] = filters["to_date"]

    rows = frappe.db.sql(
        f"""
        SELECT
            gl.mine,
            gl.company,
            c.default_currency AS currency,
            SUM(CASE WHEN acc.root_type = 'Income' THEN (gl.credit - gl.debit) ELSE 0 END) AS total_income,
            SUM(CASE WHEN acc.root_type = 'Expense' THEN (gl.debit - gl.credit) ELSE 0 END) AS total_expense
        FROM `tabGL Entry` gl
        INNER JOIN `tabAccount` acc ON acc.name = gl.account
        INNER JOIN `tabCompany` c ON c.name = gl.company
        WHERE {" AND ".join(conditions)}
        GROUP BY gl.mine, gl.company, c.default_currency
        ORDER BY gl.mine ASC
        """,
        values,
        as_dict=True,
    )

    for r in rows:
        r.net_margin = flt(r.total_income) - flt(r.total_expense)
        ore = frappe.db.sql(
            """
            SELECT COALESCE(SUM(accepted_quantity), 0)
            FROM `tabMine Production Log`
            WHERE docstatus = 1 AND mine = %s AND company = %s
            """,
            (r.mine, r.company),
        )[0][0]
        r.ore_extracted = flt(ore)
        r.cost_per_tonne = (flt(r.total_expense) / r.ore_extracted) if r.ore_extracted > 0 else 0.0

    return columns, rows
