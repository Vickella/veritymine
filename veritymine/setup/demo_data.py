"""Optional demonstration dataset generator for explicitly designated non-production sites."""

import frappe
from frappe import _
from frappe.utils import add_days, nowdate
from veritymine.setup.company_setup import provision_company_setup
from veritymine.utils.security import require_roles
from veritymine.veritymine.doctype.mineral.mineral import activate_mineral_items


@frappe.whitelist()
def generate_demo_data(company=None):
    """Generate a repeatable demonstration dataset on non-production sites only."""
    require_roles(["Mining Administrator"], _("generating demo data"))
    settings = frappe.get_cached_doc("VerityMine Settings")
    if not settings.allow_demo_data_on_test_sites:
        frappe.throw(
            _("Demo data generation is disabled. Enable 'Allow Demo Data Generation' in VerityMine Settings on non-production sites only.")
        )

    company = company or settings.default_company or frappe.db.get_value("Company", {}, "name")
    if not company:
        frappe.throw(_("No Company found for demo data generation."))

    provision_company_setup(company)
    comp_settings = frappe.get_doc("Mine Company Settings", company)

    for m_name in ("Gold", "Chrome"):
        activate_mineral_items(m_name)

    if not frappe.db.exists("Mine", "Demo Gold Mine"):
        frappe.get_doc(
            {
                "doctype": "Mine",
                "mine_name": "Demo Gold Mine",
                "mine_code": "DGM-01",
                "company": company,
                "mine_type": "Underground",
                "ownership_arrangement": "Owned",
                "mining_status": "Active",
                "province": "Mashonaland West",
                "district": "Kadoma",
                "default_cost_center": comp_settings.default_cost_center,
                "default_ore_warehouse": comp_settings.default_ore_warehouse,
                "default_finished_warehouse": comp_settings.default_finished_warehouse,
                "minerals_produced": [{"mineral": "Gold", "is_primary": 1, "expected_grade": 4.5}],
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("Mine Working Area", "Demo Main Shaft"):
        frappe.get_doc(
            {
                "doctype": "Mine Working Area",
                "working_area_name": "Demo Main Shaft",
                "working_area_code": "DMS-01",
                "working_area_type": "Shaft",
                "company": company,
                "mine": "Demo Gold Mine",
                "primary_mineral": "Gold",
                "status": "Active",
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("Stockpile", "Demo ROM Pad 1"):
        frappe.get_doc(
            {
                "doctype": "Stockpile",
                "stockpile_name": "Demo ROM Pad 1",
                "stockpile_code": "SP-ROM-01",
                "company": company,
                "mine": "Demo Gold Mine",
                "mineral": "Gold",
                "warehouse": comp_settings.default_ore_warehouse,
                "ownership_type": "Company-Owned",
                "capacity_tonnes": 5000,
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("Stockpile", "Demo Custody Pad"):
        frappe.get_doc(
            {
                "doctype": "Stockpile",
                "stockpile_name": "Demo Custody Pad",
                "stockpile_code": "SP-CUST-01",
                "company": company,
                "mine": "Demo Gold Mine",
                "mineral": "Gold",
                "warehouse": comp_settings.third_party_custody_warehouse,
                "ownership_type": "Third-Party Custody",
                "capacity_tonnes": 2000,
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("Processing Plant", "Demo CIL Plant"):
        frappe.get_doc(
            {
                "doctype": "Processing Plant",
                "plant_name": "Demo CIL Plant",
                "plant_code": "CIL-01",
                "company": company,
                "mine": "Demo Gold Mine",
                "plant_type": "CIL / CIP Gold Plant",
                "input_warehouse": comp_settings.default_ore_warehouse,
                "wip_warehouse": comp_settings.default_wip_warehouse,
                "output_warehouse": comp_settings.default_finished_mineral_warehouse,
                "daily_capacity_tonnes": 150,
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("Equipment Register", "EQ-EXC-01"):
        frappe.get_doc(
            {
                "doctype": "Equipment Register",
                "equipment_code": "EQ-EXC-01",
                "equipment_name": "CAT 320D Excavator",
                "equipment_type": "Excavator",
                "company": company,
                "ownership_status": "Rental Fleet",
                "current_mine": "Demo Gold Mine",
                "meter_type": "Hour Meter",
                "current_hour_meter": 1200,
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("Mine Diary", {"title": "Demo Shift Handover"}):
        frappe.get_doc(
            {
                "doctype": "Mine Diary",
                "title": "Demo Shift Handover",
                "company": company,
                "mine": "Demo Gold Mine",
                "working_area": "Demo Main Shaft",
                "entry_category": "Production Milestone",
                "record_date": nowdate(),
                "due_date": add_days(nowdate(), 2),
                "description": "Demo operational diary entry for shift handover.",
            }
        ).insert(ignore_permissions=True)

    return {"status": "ok", "company": company}

