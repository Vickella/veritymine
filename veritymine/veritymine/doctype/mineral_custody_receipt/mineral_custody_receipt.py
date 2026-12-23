import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.security import validate_mine_hierarchy


class MineralCustodyReceipt(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            stockpile=self.custody_stockpile,
        )
        if flt(self.received_quantity) <= 0:
            frappe.throw(_("Received Quantity must be greater than zero."))
        if flt(self.moisture_pct) < 0 or flt(self.moisture_pct) >= 100:
            frappe.throw(_("Moisture (%) must be between 0 and 99.99."))
        sp = frappe.get_doc("Stockpile", self.custody_stockpile)
        if sp.ownership_type != "Third-Party Custody":
            frappe.throw(
                _("Mineral Custody Receipt must use a Third-Party Custody Stockpile, not {0}.").format(
                    sp.ownership_type
                )
            )
        self.dry_quantity = flt(self.received_quantity) * (1.0 - flt(self.moisture_pct) / 100.0)
        if self.docstatus == 0:
            self.remaining_custody_qty = flt(self.received_quantity)

    def on_submit(self):
        # Non-GL custody tracking only: updates custody stockpile physical balance, NEVER posts Stock Entry / GL
        sp = frappe.get_doc("Stockpile", self.custody_stockpile)
        sp.add_material(self.dry_quantity, self.grade)
        self.db_set("remaining_custody_qty", flt(self.received_quantity))
        self.db_set("status", "In Custody")

    def on_cancel(self):
        if flt(self.dispatched_or_settled_qty) > 0:
            frappe.throw(_("Cannot cancel Custody Receipt after material has been dispatched or transferred."))
        sp = frappe.get_doc("Stockpile", self.custody_stockpile)
        sp.remove_material(self.dry_quantity)

    def consume_custody_qty(self, qty, new_status=None):
        qty = flt(qty)
        if qty <= 0:
            return
        if qty > flt(self.remaining_custody_qty) + 0.0001:
            frappe.throw(
                _("Insufficient custody balance on {0}: available {1}, requested {2}.").format(
                    self.name, self.remaining_custody_qty, qty
                )
            )
        new_disp = flt(self.dispatched_or_settled_qty) + qty
        new_rem = max(0.0, flt(self.received_quantity) - new_disp)
        status = new_status or ("Released / Dispatched" if new_rem <= 0.0001 else "Partially Released")
        self.db_set({"dispatched_or_settled_qty": new_disp, "remaining_custody_qty": new_rem, "status": status})

