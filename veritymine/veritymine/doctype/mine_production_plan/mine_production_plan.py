import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate
from veritymine.utils.security import validate_mine_hierarchy


class MineProductionPlan(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            working_area=self.working_area,
        )
        if self.period_start and self.period_end and getdate(self.period_end) < getdate(self.period_start):
            frappe.throw(_("Period End cannot be before Period Start."))
        self.variance_tonnes = flt(self.actual_ore_tonnes) - flt(self.target_ore_tonnes)

