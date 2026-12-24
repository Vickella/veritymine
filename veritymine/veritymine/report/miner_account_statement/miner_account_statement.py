import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Posting Date"), "fieldname": "posting_date", "fieldtype": "Date", "width": 100},
        {"label": _("Document Type"), "fieldname": "doctype", "fieldtype": "Data", "width": 140},
        {"label": _("Document"), "fieldname": "voucher_no", "fieldtype": "Dynamic Link", "options": "doctype", "width": 150},
        {"label": _("Miner (Customer)"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
        {"label": _("Support Agreement"), "fieldname": "support_agreement", "fieldtype": "Link", "options": "Mining Support Agreement", "width": 145},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
        {"label": _("Charges / Invoiced"), "fieldname": "invoiced_amount", "fieldtype": "Currency", "options": "currency", "width": 125},
        {"label": _("Proceeds / Settled"), "fieldname": "settled_amount", "fieldtype": "Currency", "options": "currency", "width": 125},
        {"label": _("Outstanding"), "fieldname": "outstanding_amount", "fieldtype": "Currency", "options": "currency", "width": 120},
    ]
    conditions = ["docstatus = 1", "IFNULL(custom_mining_support_agreement, '') != ''"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("customer"):
        conditions.append("customer = %(customer)s")
        values["customer"] = filters["customer"]

    invoices = frappe.db.sql(
        f"""
        SELECT
            posting_date, 'Sales Invoice' AS doctype, name AS voucher_no,
            customer, custom_mining_support_agreement AS support_agreement,
            currency, grand_total AS invoiced_amount,
            (grand_total - outstanding_amount) AS settled_amount,
            outstanding_amount
        FROM `tabSales Invoice`
        WHERE {" AND ".join(conditions)}
        ORDER BY posting_date ASC
        """,
        values,
        as_dict=True,
    )
    return columns, invoices
