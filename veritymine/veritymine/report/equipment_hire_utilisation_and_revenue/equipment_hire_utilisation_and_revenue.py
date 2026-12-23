import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Hire Log"), "fieldname": "name", "fieldtype": "Link", "options": "Equipment Hire Log", "width": 130},
        {"label": _("Date"), "fieldname": "log_date", "fieldtype": "Date", "width": 95},
        {"label": _("Agreement"), "fieldname": "hire_agreement", "fieldtype": "Link", "options": "Equipment Hire Agreement", "width": 140},
        {"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 140},
        {"label": _("Equipment"), "fieldname": "equipment", "fieldtype": "Link", "options": "Equipment Register", "width": 120},
        {"label": _("Basis"), "fieldname": "billing_basis", "fieldtype": "Data", "width": 95},
        {"label": _("Billable Qty"), "fieldname": "billable_quantity", "fieldtype": "Float", "width": 95},
        {"label": _("Rate"), "fieldname": "rate_snapshot", "fieldtype": "Currency", "options": "currency", "width": 95},
        {"label": _("Amount"), "fieldname": "billable_amount", "fieldtype": "Currency", "options": "currency", "width": 110},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
        {"label": _("Billing Status"), "fieldname": "billing_status", "fieldtype": "Data", "width": 100},
        {"label": _("Sales Invoice"), "fieldname": "sales_invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 130},
    ]

    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("customer"):
        conditions.append("customer = %(customer)s")
        values["customer"] = filters["customer"]

    data = frappe.db.sql(
        f"""
        SELECT
            name, log_date, hire_agreement, customer, equipment, billing_basis,
            billable_quantity, rate_snapshot, billable_amount, currency,
            billing_status, sales_invoice
        FROM `tabEquipment Hire Log`
        WHERE {" AND ".join(conditions)}
        ORDER BY log_date DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
