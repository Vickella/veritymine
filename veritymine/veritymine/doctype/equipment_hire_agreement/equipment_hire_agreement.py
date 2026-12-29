import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate
from veritymine.utils.security import validate_mine_hierarchy


class EquipmentHireAgreement(Document):
    def validate(self):
        self._resolve_resources()
        validate_mine_hierarchy(company=self.company, mine=self.mine, project=self.project)
        if getdate(self.expected_return_date) < getdate(self.commencement_date):
            frappe.throw(_("Expected Return Date cannot be before Commencement Date."))
        if not self.equipment_lines:
            frappe.throw(_("At least one equipment line is required."))
        self._check_double_booking()

    def _resolve_resources(self):
        from veritymine.veritymine.doctype.mining_resource.mining_resource import get_resource_booking_defaults
        for row in self.equipment_lines or []:
            if row.resource and not row.equipment:
                defaults = get_resource_booking_defaults(row.resource)
                if defaults.get("equipment"):
                    row.equipment = defaults["equipment"]
                if not row.service_item and defaults.get("service_item"):
                    row.service_item = defaults["service_item"]
                if not row.billing_basis and defaults.get("billing_basis"):
                    row.billing_basis = defaults["billing_basis"]
                if not row.rate and defaults.get("rate"):
                    row.rate = defaults["rate"]
            elif row.equipment and not row.resource:
                row.resource = frappe.db.get_value("Equipment Register", row.equipment, "resource")

    def _check_double_booking(self):
        """Prevent equipment double-booking across overlapping periods."""
        for row in self.equipment_lines:
            overlapping = frappe.db.sql(
                """
                SELECT eha.name, eha.commencement_date, eha.expected_return_date
                FROM `tabEquipment Hire Agreement` eha
                INNER JOIN `tabEquipment Hire Line` ehl ON ehl.parent = eha.name
                WHERE eha.docstatus = 1
                  AND eha.name != %(name)s
                  AND ehl.equipment = %(equipment)s
                  AND eha.status IN ('Reserved', 'Active', 'Partially Billed', 'Overdue')
                  AND eha.commencement_date <= %(end_date)s
                  AND eha.expected_return_date >= %(start_date)s
                LIMIT 1
                """,
                {
                    "name": self.name or "",
                    "equipment": row.equipment,
                    "start_date": self.commencement_date,
                    "end_date": self.expected_return_date,
                },
                as_dict=True,
            )
            if overlapping:
                ov = overlapping[0]
                frappe.throw(
                    _("Equipment {0} is already booked on Hire Agreement {1} ({2} to {3}).").format(
                        row.equipment, ov.name, ov.commencement_date, ov.expected_return_date
                    )
                )

    def on_submit(self):
        if self.status in ("Draft", ""):
            self.db_set("status", "Active")
        for row in self.equipment_lines:
            frappe.db.set_value("Equipment Register", row.equipment, "availability_status", "On Hire")
            if row.resource:
                frappe.db.set_value("Mining Resource", row.resource, "availability_status", "On Hire")

    def on_cancel(self):
        self.db_set("status", "Cancelled")
        for row in self.equipment_lines:
            frappe.db.set_value("Equipment Register", row.equipment, "availability_status", "Available")
            if row.resource:
                frappe.db.set_value("Mining Resource", row.resource, "availability_status", "Available")


@frappe.whitelist()
def mark_equipment_returned(agreement_name, return_date=None):
    """Mark equipment hire agreement as Returned and free up equipment availability."""
    from frappe.utils import nowdate
    from veritymine.utils.security import require_roles

    require_roles(["Equipment Hire Officer", "Equipment Manager", "Mining Administrator"], _("returning hired equipment"))
    doc = frappe.get_doc("Equipment Hire Agreement", agreement_name)
    if doc.docstatus != 1:
        frappe.throw(_("Only submitted Hire Agreements can be marked as Returned."))
    doc.db_set("actual_return_date", return_date or nowdate())
    doc.db_set("status", "Returned")
    for row in doc.equipment_lines:
        frappe.db.set_value("Equipment Register", row.equipment, "availability_status", "Available")
        if row.resource:
            frappe.db.set_value("Mining Resource", row.resource, "availability_status", "Available")
    return doc.status


@frappe.whitelist()
def extend_booking(agreement_name, new_return_date):
    """Extend an active Equipment Hire Agreement after checking for overlapping bookings."""
    from veritymine.utils.security import require_roles

    require_roles(["Equipment Hire Officer", "Equipment Manager", "Mining Administrator"], _("extending booking"))
    doc = frappe.get_doc("Equipment Hire Agreement", agreement_name)
    if doc.docstatus != 1:
        frappe.throw(_("Only submitted Hire Agreements can be extended."))
    if getdate(new_return_date) <= getdate(doc.expected_return_date):
        frappe.throw(_("New Return Date must be after current Expected Return Date."))
    doc.expected_return_date = new_return_date
    doc._check_double_booking()
    doc.db_set("expected_return_date", new_return_date)
    return doc.expected_return_date


@frappe.whitelist()
def record_usage_and_invoice(agreement_name, equipment, billable_quantity, usage_date=None, create_invoice=1):
    """Create and submit Equipment Hire Log from a booking, and optionally generate a Sales Invoice."""
    from frappe.utils import flt, nowdate
    from veritymine.utils.security import require_roles
    from veritymine.veritymine.doctype.equipment_hire_log.equipment_hire_log import create_hire_sales_invoice

    require_roles(["Equipment Hire Officer", "Equipment Manager", "Mining Administrator"], _("recording hire usage"))
    doc = frappe.get_doc("Equipment Hire Agreement", agreement_name)
    if doc.docstatus != 1:
        frappe.throw(_("Hire Agreement must be submitted before recording usage."))

    hl = frappe.get_doc({
        "doctype": "Equipment Hire Log",
        "company": doc.company,
        "hire_agreement": doc.name,
        "equipment": equipment,
        "usage_date": usage_date or nowdate(),
        "opening_reading": 0.0,
        "closing_reading": flt(billable_quantity),
        "billable_quantity": flt(billable_quantity),
    }).insert()
    hl.submit()
    si_name = None
    if int(create_invoice or 0):
        si_name = create_hire_sales_invoice([hl.name], submit=0)
    return {"hire_log": hl.name, "sales_invoice": si_name}


@frappe.whitelist()
def get_booking_financial_summary(agreement_name):
    """Return billed, paid, and outstanding amounts for an Equipment Hire Agreement."""
    from frappe.utils import flt
    invs = frappe.get_all(
        "Sales Invoice",
        filters={"custom_equipment_hire_agreement": agreement_name, "docstatus": 1},
        fields=["grand_total", "outstanding_amount"],
    ) if frappe.db.has_column("Sales Invoice", "custom_equipment_hire_agreement") else []
    charged = sum(flt(i.grand_total) for i in invs)
    outstanding = sum(flt(i.outstanding_amount) for i in invs)
    return {
        "amount_charged": flt(charged, 2),
        "amount_paid": flt(charged - outstanding, 2),
        "outstanding_amount": flt(outstanding, 2),
    }


@frappe.whitelist()
def post_security_deposit(agreement_name, bank_account):
    """Record refundable rental security deposit as a Liability (never earned hire revenue)."""
    from frappe.utils import flt, nowdate
    from veritymine.utils.accounting import get_company_settings, get_default_cost_center
    from veritymine.utils.security import require_roles

    require_roles(["Equipment Hire Officer", "Mining Accountant", "Mining Administrator"], _("posting rental deposit"))
    doc = frappe.get_doc("Equipment Hire Agreement", agreement_name)
    if doc.docstatus != 1:
        frappe.throw(_("Equipment Hire Agreement must be submitted before posting a deposit."))
    if flt(doc.security_deposit_amount) <= 0:
        frappe.throw(_("Security Deposit Amount must be greater than zero."))
    if doc.deposit_journal_entry:
        frappe.throw(_("Security Deposit Journal Entry {0} is already posted.").format(doc.deposit_journal_entry))

    settings = get_company_settings(doc.company, throw_if_missing=True)
    dep_acc = settings.rental_security_deposit_account
    if not dep_acc:
        frappe.throw(_("Rental Security Deposits account must be configured for {0} in VerityMine Settings.").format(doc.company))
    cost_center = get_default_cost_center(doc.company, doc.mine, doc.project)

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Bank Entry"
    je.company = doc.company
    je.posting_date = nowdate()
    je.cheque_no = doc.name
    je.cheque_date = nowdate()
    je.user_remark = _("Refundable security deposit for Equipment Hire Agreement {0}").format(doc.name)
    je.append("accounts", {"account": bank_account, "debit_in_account_currency": flt(doc.security_deposit_amount), "cost_center": cost_center})
    je.append("accounts", {"account": dep_acc, "credit_in_account_currency": flt(doc.security_deposit_amount), "cost_center": cost_center})
    je.insert()
    je.submit()
    doc.db_set("deposit_journal_entry", je.name)
    return je.name

