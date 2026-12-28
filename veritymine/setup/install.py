import frappe
from frappe import _
from veritymine.setup.custom_fields import apply_custom_fields
from veritymine.setup.workspace_config import (
    apply_default_workspace_profile,
    restore_default_workspace_visibility,
)
from veritymine.utils.security import VERITYMINE_ROLES


MINERAL_REFERENCE_DATA = [
    ("Gold", "AU", "Precious Metal", "Tonne", "Gram", "g/t", 1, 1),
    ("Silver", "AG", "Precious Metal", "Tonne", "Gram", "g/t", 1, 1),
    ("Chrome", "CR", "Base Metal", "Tonne", "Tonne", "%", 1, 1),
    ("Lithium", "LI", "Battery / Critical Mineral", "Tonne", "Tonne", "% Li2O", 1, 1),
    ("Platinum", "PT", "Precious Metal", "Tonne", "Gram", "g/t", 1, 1),
    ("Palladium", "PD", "Precious Metal", "Tonne", "Gram", "g/t", 1, 1),
    ("Nickel", "NI", "Base Metal", "Tonne", "Tonne", "%", 1, 1),
    ("Copper", "CU", "Base Metal", "Tonne", "Tonne", "%", 1, 1),
    ("Iron Ore", "FE", "Base Metal", "Tonne", "Tonne", "%", 1, 1),
    ("Coal", "COAL", "Energy Mineral", "Tonne", "Tonne", "kcal/kg", 1, 1),
    ("Diamonds", "DIA", "Gemstone", "Tonne", "Carat", "ct/100t", 0, 1),
    ("Tin", "SN", "Base Metal", "Tonne", "Kg", "%", 1, 1),
    ("Tantalite", "TA", "Battery / Critical Mineral", "Tonne", "Kg", "% Ta2O5", 1, 1),
    ("Manganese", "MN", "Base Metal", "Tonne", "Tonne", "%", 1, 1),
    ("Graphite", "GR", "Industrial Mineral", "Tonne", "Tonne", "% C", 1, 1),
    ("Limestone", "LIME", "Industrial Mineral", "Tonne", "Tonne", "% CaCO3", 0, 0),
    ("Granite", "GRAN", "Aggregate & Construction", "Tonne", "Tonne", "Grade", 0, 0),
    ("Aggregates", "AGG", "Aggregate & Construction", "Tonne", "Tonne", "Grade", 0, 0),
    ("Other Mineral", "OTH", "Other", "Tonne", "Kg", "Grade", 0, 0),
]

ACTIVITY_TYPES = [
    ("Ore Extraction", "EXT", "Extraction"),
    ("Drilling & Blasting", "DRL", "Extraction"),
    ("Waste Stripping", "STR", "Extraction"),
    ("Ore Haulage", "HAU", "Haulage"),
    ("Crushing & Screening", "CRU", "Processing"),
    ("Milling & Grinding", "MIL", "Processing"),
    ("Beneficiation & Recovery", "BEN", "Processing"),
    ("Smelting & Refining", "SML", "Processing"),
    ("Sampling & Assay", "ASY", "Assay & Quality"),
    ("Equipment Maintenance", "MNT", "Maintenance"),
    ("Safety Inspection", "HSE", "Safety & Compliance"),
]

MINING_ITEM_GROUPS = [
    "Mineral Products",
    "Mining Consumables",
    "Processing Consumables",
    "Fuel and Lubricants",
    "Spare Parts",
    "Mining Tools",
    "Personal Protective Equipment",
    "Other Mining Supplies",
]

REQUIRED_UOMS = ["Tonne", "Gram", "Kg", "Carat", "Hour", "Day", "Km"]


def _apply_link_presentation_and_backfill():
    """Ensure human-readable Link presentation and backfill VerityMine titles."""
    from frappe.custom.doctype.property_setter.property_setter import make_property_setter
    from veritymine.utils.title_service import set_human_readable_title

    for dt, tf, sf in (
        ("Customer", "customer_name", "customer_name,customer_group,territory"),
        ("Supplier", "supplier_name", "supplier_name,supplier_group"),
        ("Employee", "employee_name", "employee_name,company,branch"),
        ("Project", "project_name", "project_name,customer,status"),
    ):
        if frappe.db.exists("DocType", dt):
            make_property_setter(dt, None, "title_field", tf, "Data", for_doctype=True)
            make_property_setter(dt, None, "show_title_field_in_link", "1", "Check", for_doctype=True)
            make_property_setter(dt, None, "search_fields", sf, "Data", for_doctype=True)

    for dt in (
        "Mine Production Log", "Mineral Processing Log", "Mineral Assay",
        "Mineral Dispatch", "Mineral Custody Receipt", "Mineral Settlement",
        "Equipment Hire Agreement", "Equipment Hire Log", "Equipment Operation Log",
        "Gold Market Price", "Mineral Movement", "Mineral Reconciliation",
        "Mining Accounting Entry", "Mining Compliance Record", "Mining Incident",
        "Weighbridge Ticket",
    ):
        if not frappe.db.exists("DocType", dt) or not frappe.db.has_column(dt, "title"):
            continue
        for name in frappe.get_all(dt, filters={"title": ["in", ["", None]]}, pluck="name", limit=500):
            doc = frappe.get_doc(dt, name)
            set_human_readable_title(doc)
            if doc.title:
                frappe.db.set_value(dt, name, "title", doc.title, update_modified=False)


def after_install():
    """Idempotent post-install configuration. Never creates financial or demo transactions."""
    ensure_uoms()
    ensure_roles()
    ensure_native_role_permissions()
    ensure_item_groups()
    ensure_business_units()
    ensure_activity_types()
    ensure_mineral_reference_data()
    apply_custom_fields()
    ensure_accounting_dimension()
    ensure_default_settings()
    apply_default_workspace_profile()
    _apply_link_presentation_and_backfill()
    frappe.db.commit()


def after_migrate():
    """Idempotent post-migrate configuration."""
    ensure_uoms()
    ensure_roles()
    ensure_native_role_permissions()
    ensure_item_groups()
    ensure_business_units()
    ensure_activity_types()
    ensure_mineral_reference_data()
    apply_custom_fields()
    ensure_accounting_dimension()
    apply_default_workspace_profile()
    _apply_link_presentation_and_backfill()


def before_uninstall():
    """Restore original workspace visibility on uninstall without deleting financial history."""
    if frappe.db.exists("DocType", "VerityMine Settings"):
        try:
            restore_default_workspace_visibility()
        except Exception:
            pass


def ensure_uoms():
    for uom_name in REQUIRED_UOMS:
        if not frappe.db.exists("UOM", uom_name):
            doc = frappe.new_doc("UOM")
            doc.uom_name = uom_name
            doc.enabled = 1
            doc.insert(ignore_permissions=True)


def ensure_roles():
    for role_name in VERITYMINE_ROLES:
        if not frappe.db.exists("Role", role_name):
            role = frappe.new_doc("Role")
            role.role_name = role_name
            role.desk_access = 1
            role.insert(ignore_permissions=True)


def ensure_native_role_permissions():
    """Idempotently grant read/operational permissions on native ERPNext DocTypes to mining roles
    so Buying, Selling, Manufacturing, Assets, Projects, CRM, Stock, and Accounting workspaces are visible."""
    from frappe.permissions import add_permission, update_permission_property

    mappings = [
        ("Project", "Mine Manager", 1, 1),
        ("Project", "Mining Supervisor", 0, 0),
        ("Asset", "Mine Manager", 1, 0),
        ("Asset", "Equipment Manager", 1, 1),
        ("Work Order", "Mine Manager", 1, 0),
        ("Work Order", "Processing Plant Manager", 1, 1),
        ("BOM", "Processing Plant Manager", 1, 1),
        ("Purchase Order", "Mine Manager", 1, 0),
        ("Purchase Invoice", "Mining Accountant", 1, 1),
        ("Sales Order", "Mine Manager", 1, 0),
        ("Sales Order", "Mining Sales Officer", 1, 1),
        ("Sales Invoice", "Mining Accountant", 1, 1),
        ("Sales Invoice", "Mining Sales Officer", 1, 1),
        ("Stock Entry", "Stores Officer", 1, 1),
        ("Stock Entry", "Mine Manager", 1, 0),
        ("Quality Inspection", "Geologist / Laboratory Officer", 1, 1),
        ("Lead", "Mining Sales Officer", 1, 1),
        ("Customer", "Mining Sales Officer", 1, 1),
        ("Supplier", "Mine Manager", 1, 0),
        ("Company", "Mine Manager", 0, 0),
        ("Company", "Mining Supervisor", 0, 0),
        ("Company", "Settlement Officer", 0, 0),
        ("Company", "Mining Accountant", 0, 0),
        ("Company", "Mining Sales Officer", 0, 0),
        ("Company", "Equipment Manager", 0, 0),
        ("Company", "Stores Officer", 0, 0),
        ("Company", "Processing Plant Manager", 0, 0),
        ("Warehouse", "Mine Manager", 0, 0),
        ("Warehouse", "Stores Officer", 0, 0),
        ("Cost Center", "Mine Manager", 0, 0),
        ("Cost Center", "Mining Accountant", 0, 0),
        ("Account", "Mining Accountant", 0, 0),
        ("Account", "Settlement Officer", 0, 0),
        ("Item", "Mine Manager", 0, 0),
        ("Item", "Stores Officer", 1, 1),
        ("Number Card", "Mine Manager", 0, 0),
        ("Dashboard Chart", "Mine Manager", 0, 0),
        ("Branch", "Mine Manager", 1, 0),
        ("Branch", "Mining Accountant", 0, 0),
        ("Branch", "Stores Officer", 0, 0),
        ("Branch", "Equipment Hire Officer", 0, 0),
    ]
    for doctype, role, allow_create, allow_write in mappings:
        if not frappe.db.exists("DocType", doctype) or not frappe.db.exists("Role", role):
            continue
        existing = frappe.db.get_value(
            "Custom DocPerm",
            {"parent": doctype, "role": role, "permlevel": 0},
            ["name", "read", "create", "write"],
            as_dict=True,
        )
        if not existing:
            add_permission(doctype, role, 0)
            existing = frappe._dict(read=0, create=0, write=0)
        if not existing.read:
            update_permission_property(doctype, role, 0, "read", 1)
        if allow_create and not existing.create:
            update_permission_property(doctype, role, 0, "create", 1)
        if allow_write and not existing.write:
            update_permission_property(doctype, role, 0, "write", 1)
        if doctype == "Branch" and not frappe.db.get_value(
            "Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}, "report"
        ):
            update_permission_property(doctype, role, 0, "report", 1)


def ensure_item_groups():
    if not frappe.db.exists("Item Group", "All Item Groups"):
        return
    for group_name in MINING_ITEM_GROUPS:
        if not frappe.db.exists("Item Group", group_name):
            ig = frappe.new_doc("Item Group")
            ig.item_group_name = group_name
            ig.parent_item_group = "All Item Groups"
            ig.insert(ignore_permissions=True)


def ensure_activity_types():
    for name, code, category in ACTIVITY_TYPES:
        if not frappe.db.exists("Mining Activity Type", name):
            doc = frappe.new_doc("Mining Activity Type")
            doc.activity_name = name
            doc.activity_code = code
            doc.activity_category = category
            doc.is_active = 1
            doc.insert(ignore_permissions=True)


def ensure_mineral_reference_data():
    for (
        name,
        code,
        classification,
        ore_uom,
        final_uom,
        grade_uom,
        req_moisture,
        req_assay,
    ) in MINERAL_REFERENCE_DATA:
        if not frappe.db.exists("Mineral", name):
            doc = frappe.new_doc("Mineral")
            doc.mineral_name = name
            doc.mineral_code = code
            doc.classification = classification
            doc.default_ore_uom = ore_uom
            doc.final_product_uom = final_uom
            doc.grade_measurement_uom = grade_uom
            doc.requires_moisture_measurement = req_moisture
            doc.requires_assay = req_assay
            doc.is_active = 1
            doc.insert(ignore_permissions=True)


def ensure_accounting_dimension():
    """Register Branch, Business Unit, Mine, and Mining Resource as ERPNext Accounting Dimensions."""
    from erpnext.accounts.doctype.accounting_dimension.accounting_dimension import (
        make_dimension_in_accounting_doctypes,
    )

    dims = [
        ("Branch", "Branch", "branch"),
        ("Business Unit", "Business Unit", "business_unit"),
        ("Mine", "Mine", "mine"),
        ("Mining Resource", "Resource", "resource"),
    ]
    for doctype, label, fieldname in dims:
        if not frappe.db.exists("DocType", doctype):
            continue
        dim_name = frappe.db.get_value("Accounting Dimension", {"document_type": doctype}, "name")
        if not dim_name:
            dim = frappe.new_doc("Accounting Dimension")
            dim.document_type = doctype
            dim.label = label
            dim.insert(ignore_permissions=True)
        else:
            dim = frappe.get_doc("Accounting Dimension", dim_name)
        if not frappe.db.has_column("GL Entry", fieldname):
            make_dimension_in_accounting_doctypes(dim)


def ensure_business_units():
    """Seed standard configurable Business Units idempotently."""
    if not frappe.db.exists("DocType", "Business Unit"):
        return
    defaults = [
        ("Mining", "MIN"),
        ("Mining Supplies", "SUP"),
        ("Equipment Hire", "HIR"),
        ("Mineral Processing", "PRC"),
        ("Administration", "ADM"),
    ]
    for name, code in defaults:
        if not frappe.db.exists("Business Unit", name):
            doc = frappe.new_doc("Business Unit")
            doc.business_unit_name = name
            doc.business_unit_code = code
            doc.is_active = 1
            doc.insert(ignore_permissions=True)


def ensure_default_settings():
    doc = frappe.get_doc("VerityMine Settings")
    if not doc.default_weight_uom and frappe.db.exists("UOM", "Tonne"):
        doc.default_weight_uom = "Tonne"
    doc.save(ignore_permissions=True)

