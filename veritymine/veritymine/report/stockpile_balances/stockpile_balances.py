import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Stockpile"), "fieldname": "name", "fieldtype": "Link", "options": "Stockpile", "width": 160},
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 140},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 130},
        {"label": _("Mineral"), "fieldname": "mineral", "fieldtype": "Link", "options": "Mineral", "width": 95},
        {"label": _("Ownership"), "fieldname": "ownership_type", "fieldtype": "Data", "width": 140},
        {"label": _("Warehouse"), "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 160},
        {"label": _("Dry Mass (t)"), "fieldname": "current_dry_tonnes", "fieldtype": "Float", "width": 110},
        {"label": _("Weighted Grade"), "fieldname": "weighted_average_grade", "fieldtype": "Float", "width": 115},
        {"label": _("Capacity (t)"), "fieldname": "capacity_tonnes", "fieldtype": "Float", "width": 100},
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
    ]
    conditions = ["1=1"]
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
            name, company, mine, mineral, ownership_type, warehouse,
            current_dry_tonnes, weighted_average_grade, capacity_tonnes, status
        FROM `tabStockpile`
        WHERE {" AND ".join(conditions)}
        ORDER BY mine ASC, name ASC
        """,
        values,
        as_dict=True,
    )
    return columns, data
