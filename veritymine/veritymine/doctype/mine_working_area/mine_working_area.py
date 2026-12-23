import frappe
from frappe import _
from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy


class MineWorkingArea(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            mining_claim=self.mining_claim,
            project=self.project,
        )
        if self.parent_working_area == self.name:
            frappe.throw(_("Working Area cannot be its own parent."))
        if self.parent_working_area:
            parent_mine = frappe.db.get_value("Mine Working Area", self.parent_working_area, "mine")
            if parent_mine != self.mine:
                frappe.throw(_("Parent Working Area must belong to the same Mine."))

