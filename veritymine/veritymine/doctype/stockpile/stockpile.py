import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.inventory import calculate_weighted_average_grade
from veritymine.utils.security import validate_mine_hierarchy


class Stockpile(Document):
    def validate(self):
        validate_mine_hierarchy(company=self.company, mine=self.mine)
        if self.warehouse:
            wh = frappe.db.get_value(
                "Warehouse",
                self.warehouse,
                ["company", "custom_is_custody_warehouse"],
                as_dict=True,
            )
            if wh:
                if wh.company != self.company:
                    frappe.throw(
                        _("Warehouse {0} belongs to company {1}, not {2}.").format(
                            self.warehouse, wh.company, self.company
                        )
                    )
                if self.ownership_type == "Third-Party Custody" and not wh.custom_is_custody_warehouse:
                    frappe.throw(
                        _("Third-Party Custody Stockpile {0} must use a designated Custody Warehouse.").format(
                            self.stockpile_name
                        )
                    )

    def add_material(self, dry_tonnes, grade):
        """Update stockpile mass and weighted average grade on receipt/blending."""
        dry_tonnes = flt(dry_tonnes)
        grade = flt(grade)
        if dry_tonnes <= 0:
            return
        if self.capacity_tonnes and (flt(self.current_dry_tonnes) + dry_tonnes) > flt(self.capacity_tonnes):
            frappe.throw(
                _("Adding {0} tonnes exceeds Stockpile {1} capacity of {2} tonnes.").format(
                    dry_tonnes, self.name, self.capacity_tonnes
                )
            )
        new_grade = calculate_weighted_average_grade(
            [
                (flt(self.current_dry_tonnes), flt(self.weighted_average_grade)),
                (dry_tonnes, grade),
            ]
        )
        self.db_set("current_dry_tonnes", flt(self.current_dry_tonnes) + dry_tonnes)
        self.db_set("weighted_average_grade", new_grade)

    def remove_material(self, dry_tonnes):
        """Reduce stockpile mass on dispatch/processing without altering remaining grade."""
        dry_tonnes = flt(dry_tonnes)
        if dry_tonnes <= 0:
            return
        remaining = flt(self.current_dry_tonnes) - dry_tonnes
        if remaining < -0.0001:
            frappe.throw(
                _("Insufficient material in Stockpile {0}: available {1}, requested {2}.").format(
                    self.name, self.current_dry_tonnes, dry_tonnes
                )
            )
        self.db_set("current_dry_tonnes", max(0.0, remaining))
