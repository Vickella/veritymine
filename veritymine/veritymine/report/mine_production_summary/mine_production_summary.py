import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Log"), "fieldname": "name", "fieldtype": "Link", "options": "Mine Production Log", "width": 140},
        {"label": _("Date"), "fieldname": "production_date", "fieldtype": "Date", "width": 100},
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 140},
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 130},
        {"label": _("Working Area"), "fieldname": "working_area", "fieldtype": "Link", "options": "Mine Working Area", "width": 130},
        {"label": _("Mineral"), "fieldname": "mineral", "fieldtype": "Link", "options": "Mineral", "width": 100},
        {"label": _("Planned Qty"), "fieldname": "planned_quantity", "fieldtype": "Float", "width": 100},
        {"label": _("Dry Qty"), "fieldname": "dry_quantity", "fieldtype": "Float", "width": 100},
        {"label": _("Accepted Qty"), "fieldname": "accepted_quantity", "fieldtype": "Float", "width": 110},
        {"label": _("Est. Grade"), "fieldname": "estimated_grade", "fieldtype": "Float", "width": 95},
        {"label": _("Stock Entry"), "fieldname": "stock_entry", "fieldtype": "Link", "options": "Stock Entry", "width": 140},
    ]

    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("mine"):
        conditions.append("mine = %(mine)s")
        values["mine"] = filters["mine"]
    if filters.get("mineral"):
        conditions.append("mineral = %(mineral)s")
        values["mineral"] = filters["mineral"]
    if filters.get("from_date"):
        conditions.append("production_date >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("production_date <= %(to_date)s")
        values["to_date"] = filters["to_date"]

    where_clause = " AND ".join(conditions)
    data = frappe.db.sql(
        f"""
        SELECT
            name, production_date, company, mine, working_area, mineral,
            planned_quantity, dry_quantity, accepted_quantity, estimated_grade, stock_entry
        FROM `tabMine Production Log`
        WHERE {where_clause}
        ORDER BY production_date DESC, name DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
