import frappe
from frappe import _
from frappe.model.document import Document


class MiningResource(Document):
    def validate(self):
        if self.parent_resource == self.name:
            frappe.throw(_("Resource cannot be its own parent."))
        if self.mine:
            mine_vals = frappe.db.get_value("Mine", self.mine, ["company", "branch"], as_dict=True)
            if mine_vals:
                if mine_vals.company != self.company:
                    frappe.throw(_("Mine {0} belongs to company {1}, not {2}.").format(
                        self.mine, mine_vals.company, self.company
                    ))
                if not self.owning_branch and mine_vals.branch:
                    self.owning_branch = mine_vals.branch


def sync_canonical_resource(
    code,
    name,
    resource_type,
    company,
    branch=None,
    business_unit=None,
    mine=None,
    location=None,
    handler=None,
    capacity=0,
    capacity_uom="Tonne",
    asset=None,
    source_doctype=None,
    source_document=None,
):
    """Idempotently create or update the canonical Mining Resource for a Working Area, Plant, or Equipment."""
    if not code or not company:
        return None
    if frappe.db.exists("Mining Resource", code):
        res = frappe.get_doc("Mining Resource", code)
        updates = {}
        if name and res.resource_name != name:
            updates["resource_name"] = name
        if branch and not res.owning_branch:
            updates["owning_branch"] = branch
        if business_unit and not res.business_unit:
            updates["business_unit"] = business_unit
        if mine and not res.mine:
            updates["mine"] = mine
        if updates:
            res.db_set(updates)
        return res.name

    res = frappe.new_doc("Mining Resource")
    res.resource_code = code
    res.resource_name = name or code
    res.resource_type = resource_type
    res.company = company
    res.owning_branch = branch
    res.business_unit = business_unit
    res.mine = mine
    res.current_operating_location = location
    res.responsible_handler = handler
    res.capacity = capacity or 0
    if capacity_uom and frappe.db.exists("UOM", capacity_uom):
        res.capacity_uom = capacity_uom
    res.asset = asset
    res.source_doctype = source_doctype
    res.source_document = source_document
    res.insert(ignore_permissions=True)
    return res.name
