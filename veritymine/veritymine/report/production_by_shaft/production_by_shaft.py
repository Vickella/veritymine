import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Mine"), "fieldname": "mine", "fieldtype": "Link", "options": "Mine", "width": 150},
        {"label": _("Working Area / Shaft"), "fieldname": "working_area", "fieldtype": "Link", "options": "Mine Working Area", "width": 160},
        {"label": _("Mineral"), "fieldname": "mineral", "fieldtype": "Link", "options": "Mineral", "width": 100},
        {"label": _("Total Logs"), "fieldname": "log_count", "fieldtype": "Int", "width": 90},
        {"label": _("Planned Qty"), "fieldname": "planned_qty", "fieldtype": "Float", "width": 110},
        {"label": _("Accepted Qty"), "fieldname": "accepted_qty", "fieldtype": "Float", "width": 110},
        {"label": _("Dry Qty"), "fieldname": "dry_qty", "fieldtype": "Float", "width": 110},
        {"label": _("Waste Qty"), "fieldname": "waste_qty", "fieldtype": "Float", "width": 110},
        {"label": _("Avg Est. Grade"), "fieldname": "avg_grade", "fieldtype": "Float", "width": 110},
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
            mine,
            COALESCE(NULLIF(working_area, ''), 'Unassigned') AS working_area,
            mineral,
            COUNT(name) AS log_count,
            SUM(planned_quantity) AS planned_qty,
            SUM(accepted_quantity) AS accepted_qty,
            SUM(dry_quantity) AS dry_qty,
            SUM(waste_quantity) AS waste_qty,
            CASE WHEN SUM(dry_quantity) > 0 THEN SUM(dry_quantity * estimated_grade) / SUM(dry_quantity) ELSE 0 END AS avg_grade
        FROM `tabMine Production Log`
        WHERE {" AND ".join(conditions)}
        GROUP BY mine, working_area, mineral
        ORDER BY mine ASC, accepted_qty DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
