import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate
from veritymine.utils.security import validate_mine_hierarchy


class MiningSupportAgreement(Document):
    def validate(self):
        validate_mine_hierarchy(company=self.company, mine=self.mine, project=self.project)
        if self.expiry_date and getdate(self.expiry_date) < getdate(self.commencement_date):
            frappe.throw(_("Expiry Date cannot be before Commencement Date."))
        # Verify counterparty linkage if both customer and supplier are specified
        if self.customer and self.supplier:
            linked_sup = frappe.db.get_value("Customer", self.customer, "custom_linked_supplier")
            if linked_sup and linked_sup != self.supplier:
                frappe.throw(
                    _("Customer {0} is linked to Supplier {1}, not {2}.").format(
                        self.customer, linked_sup, self.supplier
                    )
                )

    def on_submit(self):
        if self.status == "Draft":
            self.db_set("status", "Active")

    def on_cancel(self):
        self.db_set("status", "Closed")


@frappe.whitelist()
def get_agreement_balances(agreement_name):
    """Compute live reconciled balances from submitted native Sales Invoices and Mineral Settlements."""
    doc = frappe.get_doc("Mining Support Agreement", agreement_name)
    si_totals = frappe.db.sql(
        """
        SELECT
            COALESCE(SUM(grand_total), 0) AS total_invoiced,
            COALESCE(SUM(outstanding_amount), 0) AS total_outstanding
        FROM `tabSales Invoice`
        WHERE docstatus = 1
          AND company = %(company)s
          AND customer = %(customer)s
          AND custom_mining_support_agreement = %(agreement)s
        """,
        {"company": doc.company, "customer": doc.customer, "agreement": doc.name},
        as_dict=True,
    )[0]

    settlement_totals = frappe.db.sql(
        """
        SELECT
            COALESCE(SUM(gross_settlement_value), 0) AS total_proceeds,
            COALESCE(SUM(total_recovered_charges), 0) AS total_recovered,
            COALESCE(SUM(net_payable_to_miner), 0) AS net_payable
        FROM `tabMineral Settlement`
        WHERE docstatus = 1
          AND company = %(company)s
          AND support_agreement = %(agreement)s
        """,
        {"company": doc.company, "agreement": doc.name},
        as_dict=True,
    )[0]

    balances = {
        "total_invoiced_charges": flt(si_totals.total_invoiced),
        "outstanding_receivables": flt(si_totals.total_outstanding),
        "total_mineral_proceeds": flt(settlement_totals.total_proceeds),
        "total_recovered": flt(settlement_totals.total_recovered),
        "net_payable_to_miner": flt(settlement_totals.net_payable),
    }
    doc.db_set(balances)
    return balances
