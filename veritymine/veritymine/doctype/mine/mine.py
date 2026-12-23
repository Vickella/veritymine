import frappe
from frappe import _
from frappe.model.document import Document


class Mine(Document):
    def validate(self):
        if self.default_cost_center:
            cc_company = frappe.db.get_value("Cost Center", self.default_cost_center, "company")
            if cc_company != self.company:
                frappe.throw(
                    _("Cost Center {0} belongs to company {1}, not {2}.").format(
                        self.default_cost_center, cc_company, self.company
                    )
                )
        for wh_field in ("default_ore_warehouse", "default_finished_warehouse"):
            wh = self.get(wh_field)
            if wh:
                wh_company = frappe.db.get_value("Warehouse", wh, "company")
                if wh_company != self.company:
                    frappe.throw(
                        _("Warehouse {0} belongs to company {1}, not {2}.").format(
                            wh, wh_company, self.company
                        )
                    )

