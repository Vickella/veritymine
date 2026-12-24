import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Support Agreement"), "fieldname": "name", "fieldtype": "Link", "options": "Mining Support Agreement", "width": 150},
        {"label": _("Title"), "fieldname": "agreement_title", "fieldtype": "Data", "width": 170},
        {"label": _("Miner (Customer)"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
        {"label": _("Support Limit"), "fieldname": "approved_support_limit", "fieldtype": "Currency", "options": "currency", "width": 120},
        {"label": _("Invoiced Charges"), "fieldname": "total_invoiced_charges", "fieldtype": "Currency", "options": "currency", "width": 125},
        {"label": _("Outstanding Receivables"), "fieldname": "outstanding_receivables", "fieldtype": "Currency", "options": "currency", "width": 140},
        {"label": _("Total Recovered"), "fieldname": "total_recovered", "fieldtype": "Currency", "options": "currency", "width": 120},
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 95},
    ]
    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]

    data = frappe.db.sql(
        f"""
        SELECT
            name, agreement_title, customer, currency, approved_support_limit,
            total_invoiced_charges, outstanding_receivables, total_recovered, status
        FROM `tabMining Support Agreement`
        WHERE {" AND ".join(conditions)}
        ORDER BY outstanding_receivables DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
