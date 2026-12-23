import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.security import validate_mine_hierarchy

SUPPORTED_WEIGHT_UOMS = {"Tonne", "Kg", "Gram", "Pound"}


class WeighbridgeTicket(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            working_area=self.source_working_area,
            stockpile=self.destination_stockpile,
        )
        if self.weight_uom not in SUPPORTED_WEIGHT_UOMS:
            frappe.throw(_("Unsupported Weight UOM {0}.").format(self.weight_uom))
        if flt(self.gross_weight) < 0 or flt(self.tare_weight) < 0:
            frappe.throw(_("Gross Weight and Tare Weight cannot be negative."))
        if flt(self.gross_weight) < flt(self.tare_weight):
            frappe.throw(_("Gross Weight ({0}) cannot be less than Tare Weight ({1}).").format(
                self.gross_weight, self.tare_weight
            ))
        if flt(self.moisture_pct) < 0 or flt(self.moisture_pct) >= 100:
            frappe.throw(_("Moisture (%) must be between 0 and 99.99."))
        if self.manual_override and not self.override_reason:
            frappe.throw(_("Override Audit Reason is required when Manual Weight Override is checked."))

        self.net_weight = flt(self.gross_weight) - flt(self.tare_weight)
        self.dry_weight = self.net_weight * (1.0 - flt(self.moisture_pct) / 100.0)

        if self.external_scale_reference:
            dup = frappe.db.exists(
                "Weighbridge Ticket",
                {
                    "external_scale_reference": self.external_scale_reference,
                    "name": ["!=", self.name],
                    "docstatus": ["!=", 2],
                },
            )
            if dup:
                frappe.throw(
                    _("Duplicate External Scale Reference {0} already exists on {1}.").format(
                        self.external_scale_reference, dup
                    )
                )

    def on_submit(self):
        if self.approval_status != "Verified":
            frappe.throw(_("Weighbridge Ticket must be Verified before submission."))
        # Measurement evidence only: never independently posts a Stock Entry.
