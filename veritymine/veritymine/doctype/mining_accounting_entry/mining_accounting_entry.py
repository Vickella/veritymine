import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.accounting import get_default_cost_center, validate_account_company_and_type
from veritymine.utils.dimensions import apply_dimensions_to_target, inherit_mining_dimensions
from veritymine.utils.security import validate_mine_hierarchy


class MiningAccountingEntry(Document):
    def validate(self):
        inherit_mining_dimensions(self)
        validate_mine_hierarchy(company=self.company, mine=self.mine, project=self.project)
        if flt(self.amount) <= 0:
            frappe.throw(_("Amount must be greater than zero."))
        if self.debit_account == self.credit_account:
            frappe.throw(_("Debit Account and Credit Account cannot be the same."))
        validate_account_company_and_type(self.debit_account, self.company)
        validate_account_company_and_type(self.credit_account, self.company)

    def on_submit(self):
        if self.approval_status != "Approved":
            frappe.throw(_("Mining Accounting Entry must be Approved before submission."))
        if self.journal_entry:
            return
        cost_center = get_default_cost_center(self.company, self.mine, self.project)
        je = frappe.new_doc("Journal Entry")
        je.voucher_type = "Journal Entry"
        je.company = self.company
        je.posting_date = self.posting_date
        je.user_remark = f"{self.accounting_policy_type}: {self.policy_basis_notes}"
        if frappe.db.has_column("Journal Entry", "custom_mine") and self.mine:
            je.custom_mine = self.mine
        je.append("accounts", {"account": self.debit_account, "debit_in_account_currency": flt(self.amount), "cost_center": cost_center, "project": self.project})
        je.append("accounts", {"account": self.credit_account, "credit_in_account_currency": flt(self.amount), "cost_center": cost_center, "project": self.project})
        apply_dimensions_to_target(je, source_doc=self)
        je.insert()
        je.submit()
        self.db_set("journal_entry", je.name)

    def on_cancel(self):
        if self.journal_entry and frappe.db.get_value("Journal Entry", self.journal_entry, "docstatus") == 1:
            frappe.get_doc("Journal Entry", self.journal_entry).cancel()
