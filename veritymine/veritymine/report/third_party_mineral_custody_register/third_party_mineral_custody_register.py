import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Custody Receipt"), "fieldname": "name", "fieldtype": "Link", "options": "Mineral Custody Receipt", "width": 140},
        {"label": _("Receipt Date"), "fieldname": "receipt_date", "fieldtype": "Date", "width": 100},
        {"label": _("Owner / Principal"), "fieldname": "principal_customer", "fieldtype": "Link", "options": "Customer", "width": 150},
        {"label": _("Mineral"), "fieldname": "mineral", "fieldtype": "Link", "options": "Mineral", "width": 95},
        {"label": _("Stockpile"), "fieldname": "custody_stockpile", "fieldtype": "Link", "options": "Stockpile", "width": 130},
        {"label": _("Received Qty"), "fieldname": "received_quantity", "fieldtype": "Float", "width": 105},
        {"label": _("Dispatched Qty"), "fieldname": "dispatched_or_settled_qty", "fieldtype": "Float", "width": 110},
        {"label": _("Remaining Custody"), "fieldname": "remaining_custody_qty", "fieldtype": "Float", "width": 120},
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 120},
    ]

    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("principal_customer"):
        conditions.append("principal_customer = %(principal_customer)s")
        values["principal_customer"] = filters["principal_customer"]

    data = frappe.db.sql(
        f"""
        SELECT
            name, receipt_date, principal_customer, mineral, custody_stockpile,
            received_quantity, dispatched_or_settled_qty, remaining_custody_qty, status
        FROM `tabMineral Custody Receipt`
        WHERE {" AND ".join(conditions)}
        ORDER BY receipt_date DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
