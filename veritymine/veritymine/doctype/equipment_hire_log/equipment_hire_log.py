import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate
from veritymine.utils.accounting import get_company_settings, get_default_cost_center
from veritymine.utils.security import require_roles


class EquipmentHireLog(Document):
    def validate(self):
        eha = frappe.get_doc("Equipment Hire Agreement", self.hire_agreement)
        if eha.docstatus != 1:
            frappe.throw(_("Equipment Hire Agreement {0} must be submitted.").format(self.hire_agreement))
        self.company = eha.company
        self.customer = eha.customer
        self.currency = eha.currency

        if flt(self.closing_reading) < flt(self.opening_reading):
            frappe.throw(_("Closing Reading cannot be less than Opening Reading."))
        if flt(self.billable_quantity) < 0:
            frappe.throw(_("Billable Quantity cannot be negative."))

        # Find matching equipment line on Hire Agreement for rate snapshot
        matched_line = None
        for row in eha.equipment_lines:
            if row.equipment == self.equipment:
                matched_line = row
                break
        if not matched_line:
            frappe.throw(
                _("Equipment {0} is not listed on Hire Agreement {1}.").format(
                    self.equipment, self.hire_agreement
                )
            )

        self.billing_basis = matched_line.billing_basis
        self.rate_snapshot = flt(matched_line.rate)
        if self.billing_basis == "Fixed Contract Amount":
            self.billable_amount = self.rate_snapshot
        else:
            self.billable_amount = max(
                flt(self.billable_quantity) * self.rate_snapshot,
                flt(matched_line.minimum_charge) if flt(self.billable_quantity) > 0 else 0.0,
            )

    def on_cancel(self):
        if self.sales_invoice:
            si_status = frappe.db.get_value("Sales Invoice", self.sales_invoice, "docstatus")
            if si_status == 1:
                frappe.throw(
                    _("Cannot cancel Equipment Hire Log {0} while linked Sales Invoice {1} is submitted.").format(
                        self.name, self.sales_invoice
                    )
                )


@frappe.whitelist()
def create_hire_sales_invoice(hire_log_names, submit=0):
    """Generate a native Sales Invoice from one or more submitted, unbilled Equipment Hire Logs."""
    require_roles(
        ["Equipment Hire Officer", "Mining Sales Officer", "Mining Accountant", "Mining Administrator"],
        _("invoicing equipment hire"),
    )
    if isinstance(hire_log_names, str):
        hire_log_names = frappe.parse_json(hire_log_names)
    if not hire_log_names:
        frappe.throw(_("Select at least one Equipment Hire Log."))

    logs = [frappe.get_doc("Equipment Hire Log", n) for n in hire_log_names]
    first = logs[0]
    eha = frappe.get_doc("Equipment Hire Agreement", first.hire_agreement)

    for log in logs:
        if log.docstatus != 1:
            frappe.throw(_("Equipment Hire Log {0} must be submitted before invoicing.").format(log.name))
        if log.sales_invoice or log.billing_status == "Billed":
            frappe.throw(_("Equipment Hire Log {0} is already billed on {1}.").format(log.name, log.sales_invoice))
        if log.company != first.company or log.customer != first.customer or log.currency != first.currency:
            frappe.throw(_("All selected Equipment Hire Logs must share the same Company, Customer, and Currency."))

    settings = get_company_settings(first.company, throw_if_missing=False)
    income_account = settings.equipment_hire_revenue_account if settings else None
    cost_center = get_default_cost_center(first.company, eha.mine, eha.project)

    si = frappe.new_doc("Sales Invoice")
    si.company = first.company
    si.customer = first.customer
    si.currency = first.currency
    si.posting_date = nowdate()
    si.project = eha.project
    if frappe.db.has_column("Sales Invoice", "custom_mine") and eha.mine:
        si.custom_mine = eha.mine
    if frappe.db.has_column("Sales Invoice", "custom_equipment_hire_agreement"):
        si.custom_equipment_hire_agreement = eha.name
    if frappe.db.has_column("Sales Invoice", "custom_mining_support_agreement") and eha.mining_support_agreement:
        si.custom_mining_support_agreement = eha.mining_support_agreement

    from veritymine.utils.dimensions import apply_dimensions_to_target
    eq_res = frappe.db.get_value("Equipment Register", first.equipment, "resource")
    eq_branch = frappe.db.get_value("Equipment Register", first.equipment, "owning_branch")
    eq_bu = frappe.db.get_value("Equipment Register", first.equipment, "business_unit") or "Equipment Hire"
    apply_dimensions_to_target(
        si,
        source_doc=eha,
        overrides={"branch": eq_branch, "business_unit": eq_bu, "resource": eq_res},
    )

    for log in logs:
        log_eha = frappe.get_doc("Equipment Hire Agreement", log.hire_agreement)
        service_item = next(
            (r.service_item for r in log_eha.equipment_lines if r.equipment == log.equipment),
            None,
        )
        if not service_item:
            frappe.throw(_("No Hire Service Item found for equipment {0}.").format(log.equipment))
        row = si.append("items", {})
        row.item_code = service_item
        row.qty = 1 if log.billing_basis == "Fixed Contract Amount" else flt(log.billable_quantity)
        row.rate = (
            flt(log.billable_amount)
            if log.billing_basis == "Fixed Contract Amount"
            else (flt(log.billable_amount) / flt(log.billable_quantity) if flt(log.billable_quantity) else flt(log.rate_snapshot))
        )
        if income_account:
            row.income_account = income_account
        if cost_center:
            row.cost_center = cost_center
        row.description = _("Equipment Hire: {0} ({1}) on {2} [{3}]").format(
            log.equipment, log.billing_basis, log.log_date, log.name
        )

    si.insert()
    if int(submit):
        si.submit()

    for log in logs:
        log.db_set("sales_invoice", si.name)
        log.db_set("billing_status", "Billed")

    if eha.status in ("Active", "Reserved"):
        eha.db_set("status", "Partially Billed")

    return si.name

