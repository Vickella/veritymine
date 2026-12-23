import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate
from veritymine.utils.security import validate_mine_hierarchy


class MineralReconciliation(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            processing_plant=self.processing_plant,
        )
        if self.period_start and self.period_end and getdate(self.period_end) < getdate(self.period_start):
            frappe.throw(_("Period End cannot be before Period Start."))

        # Physical mass balance
        self.expected_closing_mass = (
            flt(self.opening_mass_tonnes)
            + flt(self.received_mass_tonnes)
            - flt(self.processed_or_dispatched_tonnes)
            + flt(self.approved_mass_adjustments)
        )
        self.mass_variance_tonnes = flt(self.physical_closing_mass) - self.expected_closing_mass

        # Mineral content reconciliation
        self.estimated_feed_content = flt(self.feed_dry_tonnes) * flt(self.average_feed_grade)
        total_available = flt(self.opening_mineral_content) + self.estimated_feed_content
        available_for_recovery = total_available - flt(self.closing_wip_content)

        if available_for_recovery > 0:
            self.recovery_pct = (flt(self.verified_recovered_content) / available_for_recovery) * 100.0
        else:
            self.recovery_pct = 0.0

        total_accounted = (
            flt(self.verified_recovered_content)
            + flt(self.byproduct_content)
            + flt(self.closing_wip_content)
            + flt(self.tailings_residue_content)
            + flt(self.verified_losses_content)
        )
        self.unexplained_variance_content = total_available - total_accounted

        if total_available > 0:
            self.variance_pct = abs(self.unexplained_variance_content) / total_available * 100.0
        else:
            self.variance_pct = 0.0

        tol = flt(self.tolerance_pct)
        self.within_tolerance = 1 if self.variance_pct <= tol else 0

    def on_submit(self):
        if self.approval_status != "Approved":
            frappe.throw(_("Mineral Reconciliation must be Approved before submission."))
        if not self.within_tolerance and not self.investigation_notes:
            frappe.throw(
                _("Variance ({0:.2f}%) exceeds tolerance ({1:.2f}%). Please provide Variance & Sampling Uncertainty Notes.").format(
                    self.variance_pct, self.tolerance_pct
                )
            )

