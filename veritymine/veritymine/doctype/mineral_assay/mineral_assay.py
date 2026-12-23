import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.security import validate_mine_hierarchy


class MineralAssay(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            working_area=self.working_area,
        )
        if flt(self.grade_result) < 0:
            frappe.throw(_("Grade Result cannot be negative."))
        if flt(self.purity_pct) < 0 or flt(self.purity_pct) > 100:
            frappe.throw(_("Purity (%) must be between 0 and 100."))
        if flt(self.moisture_pct) < 0 or flt(self.moisture_pct) >= 100:
            frappe.throw(_("Moisture (%) must be between 0 and 99.99."))

    def on_submit(self):
        if self.verification_status != "Approved":
            frappe.throw(_("Mineral Assay must have Verification Status 'Approved' before submission."))
        # Update Batch grade metadata without altering financial inventory valuation
        if self.batch_no and frappe.db.has_column("Batch", "custom_grade"):
            frappe.db.set_value(
                "Batch",
                self.batch_no,
                {
                    "custom_grade": flt(self.grade_result),
                    "custom_moisture_pct": flt(self.moisture_pct),
                },
            )

