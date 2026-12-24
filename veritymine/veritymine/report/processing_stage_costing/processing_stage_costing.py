import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Processing Log"), "fieldname": "name", "fieldtype": "Link", "options": "Mineral Processing Log", "width": 140},
        {"label": _("Date"), "fieldname": "processing_date", "fieldtype": "Date", "width": 95},
        {"label": _("Plant"), "fieldname": "processing_plant", "fieldtype": "Link", "options": "Processing Plant", "width": 130},
        {"label": _("Stage"), "fieldname": "processing_stage", "fieldtype": "Data", "width": 120},
        {"label": _("Ownership"), "fieldname": "ownership_mode", "fieldtype": "Data", "width": 130},
        {"label": _("Input Dry (t)"), "fieldname": "total_input_dry_qty", "fieldtype": "Float", "width": 100},
        {"label": _("Output Qty"), "fieldname": "total_output_qty", "fieldtype": "Float", "width": 100},
        {"label": _("Labour Cost"), "fieldname": "labour_cost", "fieldtype": "Currency", "width": 100},
        {"label": _("Fuel Cost"), "fieldname": "fuel_cost", "fieldtype": "Currency", "width": 95},
        {"label": _("Equip. Cost"), "fieldname": "equipment_cost", "fieldtype": "Currency", "width": 95},
        {"label": _("Consumables"), "fieldname": "consumables_cost", "fieldtype": "Currency", "width": 105},
        {"label": _("Total Stage Cost"), "fieldname": "total_stage_cost", "fieldtype": "Currency", "width": 120},
        {"label": _("Cost / Input t"), "fieldname": "cost_per_tonne", "fieldtype": "Currency", "width": 110},
        {"label": _("Stock Entry"), "fieldname": "stock_entry", "fieldtype": "Link", "options": "Stock Entry", "width": 130},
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
            name, processing_date, processing_plant, processing_stage, ownership_mode,
            total_input_dry_qty, total_output_qty, labour_cost, fuel_cost,
            equipment_cost, consumables_cost, total_stage_cost,
            CASE WHEN total_input_dry_qty > 0 THEN total_stage_cost / total_input_dry_qty ELSE 0 END AS cost_per_tonne,
            stock_entry
        FROM `tabMineral Processing Log`
        WHERE {" AND ".join(conditions)}
        ORDER BY processing_date DESC, name DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
