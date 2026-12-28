import frappe
from frappe import _
from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy
from veritymine.veritymine.doctype.mining_resource.mining_resource import sync_canonical_resource


class MineWorkingArea(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            mining_claim=self.mining_claim,
            project=self.project,
        )
        if not self.branch and self.mine:
            self.branch = frappe.db.get_value("Mine", self.mine, "branch")
        if self.parent_working_area == self.name:
            frappe.throw(_("Working Area cannot be its own parent."))
        if self.parent_working_area:
            parent_mine = frappe.db.get_value("Mine Working Area", self.parent_working_area, "mine")
            if parent_mine != self.mine:
                frappe.throw(_("Parent Working Area must belong to the same Mine."))

    def on_update(self):
        res_type = self.working_area_type if self.working_area_type in ("Shaft", "Mining Pit", "Mining Block") else "Shaft"
        res_name = sync_canonical_resource(
            code=self.working_area_code or self.name,
            name=self.working_area_name,
            resource_type=res_type,
            company=self.company,
            branch=self.branch,
            business_unit=self.business_unit or "Mining",
            mine=self.mine,
            location=self.location_reference,
            handler=self.responsible_supervisor,
            capacity=self.configured_capacity,
            capacity_uom=self.capacity_uom,
            source_doctype="Mine Working Area",
            source_document=self.name,
        )
        if res_name and self.resource != res_name:
            self.db_set("resource", res_name)

