import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Dispatch"), "fieldname": "name", "fieldtype": "Link", "options": "Mineral Dispatch", "width": 140},
        {"label": _("Date"), "fieldname": "dispatch_date", "fieldtype": "Date", "width": 95},
        {"label": _("Type"), "fieldname": "dispatch_type", "fieldtype": "Data", "width": 150},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 120},
        {"label": _("Mineral"), "fieldname": "mineral", "fieldtype": "Link", "options": "Mineral", "width": 95},
        {"label": _("Buyer"), "fieldname": "buyer_customer", "fieldtype": "Link", "options": "Customer", "width": 140},
        {"label": _("Qty"), "fieldname": "dispatch_quantity", "fieldtype": "Float", "width": 95},
        {"label": _("UOM"), "fieldname": "uom", "fieldtype": "Link", "options": "UOM", "width": 75},
        {"label": _("Unit Price"), "fieldname": "unit_price", "fieldtype": "Currency", "options": "currency", "width": 100},
        {"label": _("Expected Gross"), "fieldname": "expected_gross_value", "fieldtype": "Currency", "options": "currency", "width": 120},
        {"label": _("Sales Invoice"), "fieldname": "sales_invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 130},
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
            name, dispatch_date, dispatch_type, mine, mineral, buyer_customer,
            dispatch_quantity, uom, unit_price, expected_gross_value, currency, sales_invoice
        FROM `tabMineral Dispatch`
        WHERE {" AND ".join(conditions)}
        ORDER BY dispatch_date DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
