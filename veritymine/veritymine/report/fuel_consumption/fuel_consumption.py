import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Operation Log"), "fieldname": "name", "fieldtype": "Link", "options": "Equipment Operation Log", "width": 135},
        {"label": _("Date"), "fieldname": "operation_date", "fieldtype": "Date", "width": 95},
        {"label": _("Equipment"), "fieldname": "equipment", "fieldtype": "Link", "options": "Equipment Register", "width": 130},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 120},
        {"label": _("Operating Units"), "fieldname": "operating_units", "fieldtype": "Float", "width": 110},
        {"label": _("Fuel Item"), "fieldname": "fuel_item", "fieldtype": "Link", "options": "Item", "width": 120},
        {"label": _("Fuel Issued"), "fieldname": "fuel_issued_qty", "fieldtype": "Float", "width": 100},
        {"label": _("Fuel / Unit"), "fieldname": "fuel_per_unit", "fieldtype": "Float", "width": 95},
        {"label": _("Stock Entry"), "fieldname": "fuel_stock_entry", "fieldtype": "Link", "options": "Stock Entry", "width": 130},
    ]
    conditions = ["docstatus = 1", "fuel_issued_qty > 0"]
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
            name, operation_date, equipment, mine, operating_units,
            fuel_item, fuel_issued_qty,
            CASE WHEN operating_units > 0 THEN fuel_issued_qty / operating_units ELSE 0 END AS fuel_per_unit,
            fuel_stock_entry
        FROM `tabEquipment Operation Log`
        WHERE {" AND ".join(conditions)}
        ORDER BY operation_date DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
