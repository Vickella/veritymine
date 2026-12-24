import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Equipment"), "fieldname": "equipment", "fieldtype": "Link", "options": "Equipment Register", "width": 140},
        {"label": _("Total Logs"), "fieldname": "log_count", "fieldtype": "Int", "width": 90},
        {"label": _("Billable Qty"), "fieldname": "total_billable_qty", "fieldtype": "Float", "width": 105},
        {"label": _("Billed Revenue"), "fieldname": "billed_amount", "fieldtype": "Currency", "options": "currency", "width": 125},
        {"label": _("Unbilled Revenue"), "fieldname": "unbilled_amount", "fieldtype": "Currency", "options": "currency", "width": 125},
        {"label": _("Total Hire Revenue"), "fieldname": "total_revenue", "fieldtype": "Currency", "options": "currency", "width": 135},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
    ]
    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]

    data = frappe.db.sql(
        f"""
        SELECT
            equipment,
            COUNT(name) AS log_count,
            SUM(billable_quantity) AS total_billable_qty,
            SUM(CASE WHEN billing_status = 'Billed' THEN billable_amount ELSE 0 END) AS billed_amount,
            SUM(CASE WHEN billing_status = 'Unbilled' THEN billable_amount ELSE 0 END) AS unbilled_amount,
            SUM(billable_amount) AS total_revenue,
            currency
        FROM `tabEquipment Hire Log`
        WHERE {" AND ".join(conditions)}
        GROUP BY equipment, currency
        ORDER BY total_revenue DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
