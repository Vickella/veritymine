import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.dimensions import apply_dimensions_to_target, inherit_mining_dimensions
from veritymine.utils.security import validate_mine_hierarchy


class MineralDispatch(Document):
    def validate(self):
        inherit_mining_dimensions(self)
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            stockpile=self.source_stockpile,
        )
        if flt(self.dispatch_quantity) <= 0:
            frappe.throw(_("Dispatch Quantity must be greater than zero."))
        if self.pricing_method == "Fine Gold Content Pricing" and flt(self.grade_or_purity) > 0:
            fine_grams = flt(self.dispatch_quantity) * flt(self.grade_or_purity) / 100.0
            self.expected_gross_value = fine_grams * flt(self.unit_price)
        else:
            self.expected_gross_value = flt(self.dispatch_quantity) * flt(self.unit_price)

        if self.dispatch_type in ("Third-Party Agency Dispatch", "Return to Mineral Owner"):
            if not self.custody_receipt and not self.source_stockpile:
                frappe.throw(_("Custody Receipt or Custody Stockpile is required for third-party dispatch."))
            if self.custody_receipt:
                cr = frappe.get_doc("Mineral Custody Receipt", self.custody_receipt)
                if cr.docstatus != 1:
                    frappe.throw(_("Custody Receipt {0} must be submitted.").format(self.custody_receipt))
                if flt(self.dispatch_quantity) > flt(cr.remaining_custody_qty) + 0.0001:
                    frappe.throw(
                        _("Dispatch quantity ({0}) exceeds remaining custody balance ({1}) on {2}.").format(
                            self.dispatch_quantity, cr.remaining_custody_qty, cr.name
                        )
                    )

    def on_submit(self):
        if self.custody_receipt:
            cr = frappe.get_doc("Mineral Custody Receipt", self.custody_receipt)
            cr.consume_custody_qty(self.dispatch_quantity)
        if self.source_stockpile:
            sp = frappe.get_doc("Stockpile", self.source_stockpile)
            sp.remove_material(self.dispatch_quantity)

    def on_cancel(self):
        if self.sales_invoice and frappe.db.get_value("Sales Invoice", self.sales_invoice, "docstatus") == 1:
            frappe.throw(_("Cancel linked Sales Invoice {0} before cancelling Mineral Dispatch.").format(self.sales_invoice))
        if self.custody_receipt:
            cr = frappe.get_doc("Mineral Custody Receipt", self.custody_receipt)
            new_disp = max(0.0, flt(cr.dispatched_or_settled_qty) - flt(self.dispatch_quantity))
            new_rem = flt(cr.received_quantity) - new_disp
            status = "In Custody" if new_disp == 0 else "Partially Released"
            cr.db_set({"dispatched_or_settled_qty": new_disp, "remaining_custody_qty": new_rem, "status": status})
        if self.source_stockpile:
            sp = frappe.get_doc("Stockpile", self.source_stockpile)
            sp.add_material(self.dispatch_quantity, self.grade_or_purity)


@frappe.whitelist()
def create_own_mineral_sales_invoice(dispatch_name, submit=0):
    """Create a native Sales Invoice (with stock update) for a submitted Sale of Own Minerals dispatch."""
    from frappe.utils import nowdate
    from veritymine.utils.accounting import get_company_settings, get_default_cost_center
    from veritymine.utils.security import require_roles

    require_roles(["Mining Sales Officer", "Mining Accountant", "Mining Administrator"], _("invoicing mineral dispatch"))
    doc = frappe.get_doc("Mineral Dispatch", dispatch_name)
    if doc.docstatus != 1:
        frappe.throw(_("Mineral Dispatch {0} must be submitted before invoicing.").format(doc.name))
    if doc.dispatch_type != "Sale of Own Minerals":
        frappe.throw(_("Only 'Sale of Own Minerals' dispatches can generate a company Sales Invoice."))
    if doc.sales_invoice:
        frappe.throw(_("Sales Invoice {0} is already linked to {1}.").format(doc.sales_invoice, doc.name))
    if not doc.buyer_customer or not doc.item_code:
        frappe.throw(_("Buyer Customer and Mineral Item are required to create a Sales Invoice."))

    settings = get_company_settings(doc.company, throw_if_missing=False)
    income_account = settings.mineral_sales_account if settings else None
    cost_center = get_default_cost_center(doc.company, doc.mine, doc.project)
    warehouse = (
        frappe.db.get_value("Stockpile", doc.source_stockpile, "warehouse")
        if doc.source_stockpile
        else (settings.default_finished_mineral_warehouse if settings else None)
    )

    si = frappe.new_doc("Sales Invoice")
    si.company = doc.company
    si.customer = doc.buyer_customer
    si.currency = doc.currency or frappe.get_cached_value("Company", doc.company, "default_currency")
    si.posting_date = doc.dispatch_date or nowdate()
    si.update_stock = 1 if warehouse else 0
    si.project = doc.project
    if frappe.db.has_column("Sales Invoice", "custom_mine") and doc.mine:
        si.custom_mine = doc.mine
    if frappe.db.has_column("Sales Invoice", "custom_mineral_dispatch"):
        si.custom_mineral_dispatch = doc.name

    row = si.append("items", {})
    row.item_code = doc.item_code
    if doc.pricing_method == "Fine Gold Content Pricing" and flt(doc.grade_or_purity) > 0:
        row.qty = flt(doc.dispatch_quantity) * flt(doc.grade_or_purity) / 100.0
    else:
        row.qty = flt(doc.dispatch_quantity)
    row.rate = flt(doc.unit_price)
    if warehouse:
        row.warehouse = warehouse
    if doc.batch_no:
        row.batch_no = doc.batch_no
    if income_account:
        row.income_account = income_account
    if cost_center:
        row.cost_center = cost_center

    apply_dimensions_to_target(si, source_doc=doc)
    si.insert()
    if int(submit):
        si.submit()
    doc.db_set("sales_invoice", si.name)
    return si.name

