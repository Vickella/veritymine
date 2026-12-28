import frappe
from frappe import _
from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy
from veritymine.veritymine.doctype.mining_resource.mining_resource import sync_canonical_resource


class EquipmentRegister(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.current_mine,
            project=self.current_project,
        )
        if not self.owning_branch and self.current_mine:
            self.owning_branch = frappe.db.get_value("Mine", self.current_mine, "branch")
        if self.asset:
            asset_company = frappe.db.get_value("Asset", self.asset, "company")
            if asset_company != self.company:
                frappe.throw(
                    _("Asset {0} belongs to company {1}, not {2}.").format(
                        self.asset, asset_company, self.company
                    )
                )

    def on_update(self):
        valid_types = {"Truck", "Excavator", "Compressor", "Generator", "Crusher", "Roundmill", "Ball Mill", "Tank", "Boiler", "Pump"}
        res_type = self.equipment_type if self.equipment_type in valid_types else "Other"
        res_name = sync_canonical_resource(
            code=self.equipment_code,
            name=self.equipment_name,
            resource_type=res_type,
            company=self.company,
            branch=self.owning_branch,
            business_unit=self.business_unit or "Equipment Hire",
            mine=self.current_mine,
            handler=self.responsible_operator,
            asset=self.asset,
            source_doctype="Equipment Register",
            source_document=self.name,
        )
        if res_name and self.resource != res_name:
            self.db_set("resource", res_name)

