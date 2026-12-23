import frappe
from frappe import _
from frappe.model.document import Document


class Mineral(Document):
    def get_item_for_classification(self, classification):
        for row in self.item_mappings:
            if row.is_active and row.product_classification == classification:
                return row.item_code
        return None


@frappe.whitelist()
def activate_mineral_items(mineral_name, classifications=None):
    """Create or link native ERPNext Items for selected product classifications of a Mineral."""
    from veritymine.utils.security import require_roles

    require_roles(["Mining Administrator", "Mine Manager"], _("activating mineral items"))
    mineral = frappe.get_doc("Mineral", mineral_name)
    if isinstance(classifications, str):
        classifications = frappe.parse_json(classifications)
    if not classifications:
        classifications = ["Run-of-Mine Ore", "Concentrate", "Finished Mineral Product"]

    # Ensure Mineral Products Item Group exists
    if not frappe.db.exists("Item Group", "Mineral Products"):
        ig = frappe.new_doc("Item Group")
        ig.item_group_name = "Mineral Products"
        ig.parent_item_group = "All Item Groups"
        ig.insert(ignore_permissions=True)

    created = []
    existing_map = {r.product_classification: r.item_code for r in mineral.item_mappings}
    for cls in classifications:
        if cls in existing_map:
            continue
        item_code = f"{mineral.mineral_code}-{cls}".upper().replace(" ", "-")[:140]
        uom = mineral.final_product_uom if cls == "Finished Mineral Product" else mineral.default_ore_uom
        if not frappe.db.exists("Item", item_code):
            item = frappe.new_doc("Item")
            item.item_code = item_code
            item.item_name = f"{mineral.mineral_name} - {cls}"
            item.item_group = "Mineral Products"
            item.stock_uom = uom
            item.is_stock_item = 1
            item.has_batch_no = 1
            item.create_new_batch = 1
            if frappe.db.has_column("Item", "custom_is_mining_item"):
                item.custom_is_mining_item = 1
                item.custom_mineral = mineral.name
                item.custom_mineral_product_type = cls
            item.insert(ignore_permissions=True)
            created.append(item_code)
        mineral.append(
            "item_mappings",
            {
                "product_classification": cls,
                "item_code": item_code,
                "is_active": 1,
            },
        )
    mineral.save(ignore_permissions=True)
    return {"created": created, "mineral": mineral.name}

