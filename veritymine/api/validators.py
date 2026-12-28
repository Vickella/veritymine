import frappe
from frappe import _
from veritymine.utils.dimensions import propagate_native_mining_dimensions
from veritymine.utils.security import validate_mine_hierarchy


def validate_mining_project(doc, method=None):
    if getattr(doc, "custom_is_mining_project", 0):
        validate_mine_hierarchy(
            company=doc.company,
            mine=getattr(doc, "custom_mine", None),
            mining_claim=getattr(doc, "custom_mining_claim", None),
            working_area=getattr(doc, "custom_working_area", None),
        )


def validate_mining_stock_entry(doc, method=None):
    propagate_native_mining_dimensions(doc)
    mine = getattr(doc, "custom_mine", None) or getattr(doc, "mine", None)
    if mine:
        validate_mine_hierarchy(company=doc.company, mine=mine, project=doc.project)


def validate_mining_sales_invoice(doc, method=None):
    propagate_native_mining_dimensions(doc)
    mine = getattr(doc, "custom_mine", None) or getattr(doc, "mine", None)
    if mine:
        validate_mine_hierarchy(company=doc.company, mine=mine, project=doc.project)


def on_cancel_mining_sales_invoice(doc, method=None):
    """Unlink Equipment Hire Logs if a hire invoice is cancelled so they can be re-billed cleanly."""
    doc.ignore_linked_doctypes = list(getattr(doc, "ignore_linked_doctypes", [])) + ["Equipment Hire Log"]
    if frappe.db.table_exists("tabEquipment Hire Log"):
        hire_logs = frappe.get_all(
            "Equipment Hire Log",
            filters={"sales_invoice": doc.name},
            pluck="name",
        )
        for log_name in hire_logs:
            frappe.db.set_value(
                "Equipment Hire Log",
                log_name,
                {"sales_invoice": None, "billing_status": "Unbilled"},
                update_modified=False,
            )


def validate_mining_purchase_invoice(doc, method=None):
    propagate_native_mining_dimensions(doc)
    mine = getattr(doc, "custom_mine", None) or getattr(doc, "mine", None)
    if mine:
        validate_mine_hierarchy(company=doc.company, mine=mine, project=doc.project)


def validate_native_mining_dimensions(doc, method=None):
    """Generic validate hook for ERPNext transactions & Asset docs to propagate dimensions."""
    propagate_native_mining_dimensions(doc)
    mine = getattr(doc, "custom_mine", None) or getattr(doc, "mine", None)
    if mine and getattr(doc, "company", None):
        validate_mine_hierarchy(company=doc.company, mine=mine, project=getattr(doc, "project", None))


def validate_mining_quality_inspection(doc, method=None):
    mine = getattr(doc, "custom_mine", None)
    if mine and getattr(doc, "company", None):
        validate_mine_hierarchy(company=doc.company, mine=mine)

