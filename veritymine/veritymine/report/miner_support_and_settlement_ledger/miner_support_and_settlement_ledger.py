import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Settlement"), "fieldname": "name", "fieldtype": "Link", "options": "Mineral Settlement", "width": 140},
        {"label": _("Date"), "fieldname": "settlement_date", "fieldtype": "Date", "width": 95},
        {"label": _("Scenario"), "fieldname": "settlement_scenario", "fieldtype": "Data", "width": 140},
        {"label": _("Miner (Customer)"), "fieldname": "miner_customer", "fieldtype": "Link", "options": "Customer", "width": 140},
        {"label": _("Support Agreement"), "fieldname": "support_agreement", "fieldtype": "Link", "options": "Mining Support Agreement", "width": 140},
        {"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
        {"label": _("Gross Value"), "fieldname": "gross_settlement_value", "fieldtype": "Currency", "options": "currency", "width": 110},
        {"label": _("Recovered Charges"), "fieldname": "total_recovered_charges", "fieldtype": "Currency", "options": "currency", "width": 120},
        {"label": _("Net Payable"), "fieldname": "net_payable_to_miner", "fieldtype": "Currency", "options": "currency", "width": 110},
        {"label": _("Unrecovered Bal"), "fieldname": "residual_unrecovered_receivables", "fieldtype": "Currency", "options": "currency", "width": 120},
        {"label": _("Recovery JE"), "fieldname": "recovery_journal_entry", "fieldtype": "Link", "options": "Journal Entry", "width": 130},
    ]

    conditions = ["docstatus = 1"]
    values = {}
    if filters.get("company"):
        conditions.append("company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("miner_customer"):
        conditions.append("miner_customer = %(miner_customer)s")
        values["miner_customer"] = filters["miner_customer"]

    data = frappe.db.sql(
        f"""
        SELECT
            name, settlement_date, settlement_scenario, miner_customer, support_agreement,
            currency, gross_settlement_value, total_recovered_charges, net_payable_to_miner,
            residual_unrecovered_receivables, recovery_journal_entry
        FROM `tabMineral Settlement`
        WHERE {" AND ".join(conditions)}
        ORDER BY settlement_date DESC
        """,
        values,
        as_dict=True,
    )
    return columns, data
