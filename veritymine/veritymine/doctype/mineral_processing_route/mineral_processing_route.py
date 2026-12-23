import frappe
from frappe import _
from frappe.model.document import Document


class MineralProcessingRoute(Document):
    def validate(self):
        if not self.stages:
            frappe.throw(_("At least one processing stage is required."))
        seen = set()
        for row in self.stages:
            if row.stage_name in seen:
                frappe.throw(_("Duplicate stage name {0} in route.").format(row.stage_name))
            seen.add(row.stage_name)

