import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate
from veritymine.utils.security import validate_mine_hierarchy


class EquipmentHireAgreement(Document):
    def validate(self):
        validate_mine_hierarchy(company=self.company, mine=self.mine, project=self.project)
        if getdate(self.expected_return_date) < getdate(self.commencement_date):
            frappe.throw(_("Expected Return Date cannot be before Commencement Date."))
        if not self.equipment_lines:
            frappe.throw(_("At least one equipment line is required."))
        self._check_double_booking()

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

    def on_cancel(self):
        self.db_set("status", "Cancelled")
        for row in self.equipment_lines:
            frappe.db.set_value("Equipment Register", row.equipment, "availability_status", "Available")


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
    return doc.status

