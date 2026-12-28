import frappe
from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy
from veritymine.veritymine.doctype.mining_resource.mining_resource import sync_canonical_resource


class ProcessingPlant(Document):
    def validate(self):
        validate_mine_hierarchy(company=self.company, mine=self.mine)
        if not self.branch and self.mine:
            self.branch = frappe.db.get_value("Mine", self.mine, "branch")

    def on_update(self):
        res_type = self.plant_type if self.plant_type in ("Tank", "Boiler", "Crusher", "Roundmill") else "Processing Facility"
        res_name = sync_canonical_resource(
            code=self.plant_code or self.name,
            name=self.plant_name,
            resource_type=res_type,
            company=self.company,
            branch=self.branch,
            business_unit=self.business_unit or "Mineral Processing",
            mine=self.mine,
            handler=self.responsible_manager,
            capacity=self.daily_capacity_tonnes,
            capacity_uom="Tonne",
            source_doctype="Processing Plant",
            source_document=self.name,
        )
        if res_name and self.resource != res_name:
            self.db_set("resource", res_name)
