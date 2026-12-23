import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.security import validate_mine_hierarchy


class MineralDispatch(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            stockpile=self.source_stockpile,
        )
        if flt(self.dispatch_quantity) <= 0:
            frappe.throw(_("Dispatch Quantity must be greater than zero."))
        self.expected_gross_value = flt(self.dispatch_quantity) * flt(self.unit_price)

        if self.dispatch_type in ("Third-Party Agency Dispatch", "Return to Mineral Owner"):
            if not self.custody_receipt and not self.source_stockpile:
                frappe.throw(_("Custody Receipt or Custody Stockpile is required for third-party dispatch."))
            if self.custody_receipt:
                cr = frappe.get_doc("Mineral Custody Receipt", self.custody_receipt)
                if cr.docstatus != 1:
                    frappe.throw(_("Custody Receipt {0} must be submitted.").format(self.custody_receipt))
                if flt(self.dispatch_quantity) > flt(cr.remaining_custody_qty) + 0.0001:
                    frappe.throw(
                        _("Dispatch quantity ({0}) exceeds remaining custody balance ({1}) on {2}.").format(
                            self.dispatch_quantity, cr.remaining_custody_qty, cr.name
                        )
                    )

    def on_submit(self):
        if self.custody_receipt:
            cr = frappe.get_doc("Mineral Custody Receipt", self.custody_receipt)
            cr.consume_custody_qty(self.dispatch_quantity)
        if self.source_stockpile:
            sp = frappe.get_doc("Stockpile", self.source_stockpile)
            sp.remove_material(self.dispatch_quantity)

    def on_cancel(self):
        if self.sales_invoice and frappe.db.get_value("Sales Invoice", self.sales_invoice, "docstatus") == 1:
            frappe.throw(_("Cancel linked Sales Invoice {0} before cancelling Mineral Dispatch.").format(self.sales_invoice))
        if self.custody_receipt:
            cr = frappe.get_doc("Mineral Custody Receipt", self.custody_receipt)
            new_disp = max(0.0, flt(cr.dispatched_or_settled_qty) - flt(self.dispatch_quantity))
            new_rem = flt(cr.received_quantity) - new_disp
            status = "In Custody" if new_disp == 0 else "Partially Released"
            cr.db_set({"dispatched_or_settled_qty": new_disp, "remaining_custody_qty": new_rem, "status": status})
        if self.source_stockpile:
            sp = frappe.get_doc("Stockpile", self.source_stockpile)
            sp.add_material(self.dispatch_quantity, self.grade_or_purity)

