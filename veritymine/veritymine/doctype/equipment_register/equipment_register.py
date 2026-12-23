import frappe
from frappe import _
from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy


class EquipmentRegister(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.current_mine,
            project=self.current_project,
        )
        if self.asset:
            asset_company = frappe.db.get_value("Asset", self.asset, "company")
            if asset_company != self.company:
                frappe.throw(
                    _("Asset {0} belongs to company {1}, not {2}.").format(
                        self.asset, asset_company, self.company
                    )
                )

