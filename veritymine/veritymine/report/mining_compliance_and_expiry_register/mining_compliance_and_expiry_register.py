import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Record"), "fieldname": "name", "fieldtype": "Link", "options": "Mining Compliance Record", "width": 140},
        {"label": _("Obligation"), "fieldname": "obligation_title", "fieldtype": "Data", "width": 180},
        {"label": _("Authority"), "fieldname": "regulatory_authority", "fieldtype": "Data", "width": 180},
        {"label": _("Type"), "fieldname": "record_type", "fieldtype": "Data", "width": 140},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 120},
        {"label": _("Effective To"), "fieldname": "effective_to", "fieldtype": "Date", "width": 100},
        {"label": _("Deadline"), "fieldname": "reporting_deadline", "fieldtype": "Date", "width": 100},
        {"label": _("Royalty (%)"), "fieldname": "royalty_rate_pct", "fieldtype": "Percent", "width": 95},
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
    ]

    conditions = ["1=1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]

    data = frappe.db.sql(
        f"""
        SELECT
            name, obligation_title, regulatory_authority, record_type, mine,
            effective_to, reporting_deadline, royalty_rate_pct, status
        FROM `tabMining Compliance Record`
        WHERE {" AND ".join(conditions)}
        ORDER BY COALESCE(reporting_deadline, effective_to) ASC
        """,
        values,
        as_dict=True,
    )
    return columns, data
