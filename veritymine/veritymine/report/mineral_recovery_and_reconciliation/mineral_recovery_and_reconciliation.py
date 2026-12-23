import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Reconciliation"), "fieldname": "name", "fieldtype": "Link", "options": "Mineral Reconciliation", "width": 140},
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 130},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 120},
        {"label": _("Mineral"), "fieldname": "mineral", "fieldtype": "Link", "options": "Mineral", "width": 90},
        {"label": _("Period End"), "fieldname": "period_end", "fieldtype": "Date", "width": 100},
        {"label": _("Dry Feed (t)"), "fieldname": "feed_dry_tonnes", "fieldtype": "Float", "width": 100},
        {"label": _("Feed Grade"), "fieldname": "average_feed_grade", "fieldtype": "Float", "width": 95},
        {"label": _("Est. Contained"), "fieldname": "estimated_feed_content", "fieldtype": "Float", "width": 110},
        {"label": _("Recovered"), "fieldname": "verified_recovered_content", "fieldtype": "Float", "width": 105},
        {"label": _("Recovery (%)"), "fieldname": "recovery_pct", "fieldtype": "Percent", "width": 100},
        {"label": _("Unexplained Var"), "fieldname": "unexplained_variance_content", "fieldtype": "Float", "width": 115},
        {"label": _("Within Tol"), "fieldname": "within_tolerance", "fieldtype": "Check", "width": 80},
    ]

    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("mine"):
        conditions.append("mine = %(mine)s")
        values["mine"] = filters["mine"]

    data = frappe.db.sql(
        f"""
        SELECT
            name, company, mine, mineral, period_end, feed_dry_tonnes,
            average_feed_grade, estimated_feed_content, verified_recovered_content,
            recovery_pct, unexplained_variance_content, within_tolerance
        FROM `tabMineral Reconciliation`
        WHERE {" AND ".join(conditions)}
        ORDER BY period_end DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
