import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

SHAFT_TYPES = ("Shaft", "Mining Pit", "Mining Block")
PROCESSING_TYPES = ("Tank", "Boiler", "Crusher", "Roundmill", "Ball Mill", "Processing Facility")
EQUIPMENT_TYPES = ("Pump", "Generator", "Compressor", "Excavator", "Truck", "Other")
CATEGORY_CAPACITY_MAP = {"30 Tonne": 30.0, "50 Tonne": 50.0, "80 Tonne": 80.0}


class MiningResource(Document):
    def validate(self):
        if self.parent_resource == self.name:
            frappe.throw(_("Resource cannot be its own parent."))
        if self.mine:
            mine_vals = frappe.db.get_value("Mine", self.mine, ["company", "branch"], as_dict=True)
            if mine_vals:
                if mine_vals.company != self.company:
                    frappe.throw(
                        _("Mine {0} belongs to company {1}, not {2}.").format(
                            self.mine, mine_vals.company, self.company
                        )
                    )
                if not self.owning_branch and mine_vals.branch:
                    self.owning_branch = mine_vals.branch

        if self.capacity_category in CATEGORY_CAPACITY_MAP and flt(self.capacity) <= 0:
            self.capacity = CATEGORY_CAPACITY_MAP[self.capacity_category]

        if self.hire_eligible and self.service_item and flt(self.standard_rate) <= 0 and self.price_list:
            ip_rate = frappe.db.get_value(
                "Item Price",
                {"item_code": self.service_item, "price_list": self.price_list, "selling": 1},
                "price_list_rate",
            )
            if flt(ip_rate) > 0:
                self.standard_rate = flt(ip_rate)

    def on_update(self):
        if getattr(frappe.flags, "in_resource_sync", False):
            return
        frappe.flags.in_resource_sync = True
        try:
            self._sync_supporting_records()
            self._sync_item_price()
        finally:
            frappe.flags.in_resource_sync = False

    def _sync_item_price(self):
        if not (self.hire_eligible and self.service_item and self.price_list and flt(self.standard_rate) > 0):
            return
        existing = frappe.db.get_value(
            "Item Price",
            {"item_code": self.service_item, "price_list": self.price_list, "selling": 1},
            "name",
        )
        if not existing:
            frappe.get_doc({
                "doctype": "Item Price",
                "item_code": self.service_item,
                "price_list": self.price_list,
                "price_list_rate": flt(self.standard_rate),
                "selling": 1,
            }).insert(ignore_permissions=True)

    def _sync_supporting_records(self):
        """Auto-create/sync Mine Working Area, Processing Plant, and Equipment Register."""
        updates = {}
        # 1. Working Area for Shaft / Pit / Block
        if self.resource_type in SHAFT_TYPES and self.mine:
            wa_name = self.linked_working_area or (
                self.source_document if self.source_doctype == "Mine Working Area" else None
            ) or frappe.db.get_value("Mine Working Area", {"resource": self.name}, "name")
            area_type_map = {"Shaft": "Shaft", "Mining Pit": "Open Pit", "Mining Block": "Mining Block"}
            if not wa_name or not frappe.db.exists("Mine Working Area", wa_name):
                wa = frappe.get_doc({
                    "doctype": "Mine Working Area",
                    "area_name": self.resource_name,
                    "area_code": self.resource_code,
                    "company": self.company,
                    "branch": self.owning_branch,
                    "business_unit": self.business_unit,
                    "mine": self.mine,
                    "mining_claim": self.mining_claim,
                    "area_type": area_type_map.get(self.resource_type, "Shaft"),
                    "primary_mineral": self.primary_mineral,
                    "production_capacity": flt(self.production_capacity or self.capacity),
                    "supervisor": self.responsible_handler,
                    "status": "Active" if self.operational_status == "Active" else "Under Development",
                    "resource": self.name,
                }).insert(ignore_permissions=True)
                wa_name = wa.name
            updates["linked_working_area"] = wa_name
            if not self.source_doctype:
                updates["source_doctype"] = "Mine Working Area"
                updates["source_document"] = wa_name

        # 2. Processing Plant for Tank / Boiler / Crusher / Roundmill / Ball Mill / Facility
        if self.resource_type in PROCESSING_TYPES:
            pp_name = self.linked_processing_plant or (
                self.source_document if self.source_doctype == "Processing Plant" else None
            ) or frappe.db.get_value("Processing Plant", {"resource": self.name}, "name")
            plant_type_map = {
                "Tank": "Tank",
                "Boiler": "Boiler",
                "Crusher": "Crusher",
                "Roundmill": "Roundmill",
                "Ball Mill": "Gravity & Milling",
                "Processing Facility": "Multi-Stage Plant",
            }
            if not pp_name or not frappe.db.exists("Processing Plant", pp_name):
                pp = frappe.get_doc({
                    "doctype": "Processing Plant",
                    "plant_name": self.resource_name,
                    "plant_code": self.resource_code,
                    "company": self.company,
                    "branch": self.owning_branch,
                    "business_unit": self.business_unit,
                    "mine": self.mine,
                    "plant_type": plant_type_map.get(self.resource_type, "Processing Facility"),
                    "throughput_capacity": flt(self.capacity),
                    "capacity_uom": self.capacity_uom or "Tonne",
                    "supervisor": self.responsible_handler,
                    "availability_status": "Available" if self.availability_status == "Available" else "In Use",
                    "resource": self.name,
                }).insert(ignore_permissions=True)
                pp_name = pp.name
            updates["linked_processing_plant"] = pp_name
            if not self.source_doctype:
                updates["source_doctype"] = "Processing Plant"
                updates["source_document"] = pp_name

        # 3. Equipment Register for hire-eligible resources or mobile equipment
        if self.hire_eligible or self.resource_type in EQUIPMENT_TYPES:
            eq_name = self.linked_equipment or (
                self.source_document if self.source_doctype == "Equipment Register" else None
            ) or frappe.db.get_value("Equipment Register", {"resource": self.name}, "name")
            if not eq_name or not frappe.db.exists("Equipment Register", eq_name):
                eq = frappe.get_doc({
                    "doctype": "Equipment Register",
                    "equipment_code": self.resource_code,
                    "equipment_name": self.resource_name,
                    "equipment_type": self.equipment_type or self.resource_type,
                    "company": self.company,
                    "owning_branch": self.owning_branch,
                    "business_unit": self.business_unit,
                    "mine": self.mine,
                    "asset": self.asset,
                    "ownership_status": "Rental Fleet" if self.ownership_arrangement == "Rental Fleet" else "Owned",
                    "meter_type": {"Hours": "Hour Meter", "Kilometres": "Odometer", "Units": "Both", "None": "None"}.get(self.meter_type, "Hour Meter"),
                    "availability_status": "On Hire" if self.availability_status == "On Hire" else "Available",
                    "resource": self.name,
                }).insert(ignore_permissions=True)
                eq_name = eq.name
            updates["linked_equipment"] = eq_name
            if not self.source_doctype:
                updates["source_doctype"] = "Equipment Register"
                updates["source_document"] = eq_name

        if updates:
            self.db_set(updates, update_modified=False)


@frappe.whitelist()
def get_resource_booking_defaults(resource, customer=None, price_list=None):
    """Return linked Equipment Register, Service Item, Billing Basis, and applicable Rate."""
    res = frappe.get_doc("Mining Resource", resource)
    eq = res.linked_equipment or frappe.db.get_value("Equipment Register", {"resource": res.name}, "name")
    if not eq and res.hire_eligible:
        res.flags.ignore_permissions = True
        res._sync_supporting_records()
        eq = frappe.db.get_value("Equipment Register", {"resource": res.name}, "name")

    rate = flt(res.standard_rate)
    pl = price_list or res.price_list
    if rate <= 0 and res.service_item and pl:
        rate = flt(
            frappe.db.get_value(
                "Item Price",
                {"item_code": res.service_item, "price_list": pl, "selling": 1},
                "price_list_rate",
            )
        )
    return {
        "resource": res.name,
        "resource_name": res.resource_name,
        "resource_type": res.resource_type,
        "capacity_category": res.capacity_category,
        "equipment": eq,
        "service_item": res.service_item,
        "billing_basis": res.default_billing_basis or "Per Day",
        "rate": rate,
        "income_account": res.default_income_account,
        "company": res.company,
        "branch": res.owning_branch,
        "mine": res.mine,
    }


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
        if source_doctype == "Mine Working Area" and not res.linked_working_area:
            updates["linked_working_area"] = source_document
        elif source_doctype == "Processing Plant" and not res.linked_processing_plant:
            updates["linked_processing_plant"] = source_document
        elif source_doctype == "Equipment Register" and not res.linked_equipment:
            updates["linked_equipment"] = source_document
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
    if source_doctype == "Mine Working Area":
        res.linked_working_area = source_document
    elif source_doctype == "Processing Plant":
        res.linked_processing_plant = source_document
    elif source_doctype == "Equipment Register":
        res.linked_equipment = source_document
    res.flags.in_resource_sync = True
    try:
        res.insert(ignore_permissions=True)
    finally:
        res.flags.in_resource_sync = False
    return res.name
