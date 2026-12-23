import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.accounting import get_default_cost_center
from veritymine.utils.inventory import create_mining_stock_entry
from veritymine.utils.security import validate_mine_hierarchy


class MineralMovement(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            stockpile=self.source_stockpile,
        )
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            stockpile=self.destination_stockpile,
        )
        if self.source_stockpile == self.destination_stockpile:
            frappe.throw(_("Source Stockpile and Destination Stockpile cannot be the same."))
        if flt(self.quantity) <= 0:
            frappe.throw(_("Quantity must be greater than zero."))
        if flt(self.moisture_pct) < 0 or flt(self.moisture_pct) >= 100:
            frappe.throw(_("Moisture (%) must be between 0 and 99.99."))
        self.dry_quantity = flt(self.quantity) * (1.0 - flt(self.moisture_pct) / 100.0)

        src = frappe.get_doc("Stockpile", self.source_stockpile)
        dst = frappe.get_doc("Stockpile", self.destination_stockpile)
        if src.ownership_type != dst.ownership_type:
            frappe.throw(
                _("Cannot transfer between {0} and {1} stockpiles via Mineral Movement. Use an authorised ownership transfer.").format(
                    src.ownership_type, dst.ownership_type
                )
            )
        self.ownership_type = src.ownership_type

    def on_submit(self):
        src = frappe.get_doc("Stockpile", self.source_stockpile)
        dst = frappe.get_doc("Stockpile", self.destination_stockpile)
        grade = flt(self.grade) or flt(src.weighted_average_grade)

        src.remove_material(self.dry_quantity)
        dst.add_material(self.dry_quantity, grade)

        # Native Stock Entry only for Company-Owned inventory
        if self.ownership_type == "Company-Owned" and self.item_code:
            cost_center = get_default_cost_center(self.company, self.mine, self.project)
            se = create_mining_stock_entry(
                company=self.company,
                purpose="Material Transfer",
                posting_date=self.movement_date,
                items=[
                    {
                        "item_code": self.item_code,
                        "qty": flt(self.quantity),
                        "s_warehouse": src.warehouse,
                        "t_warehouse": dst.warehouse,
                        "batch_no": self.batch_no,
                        "cost_center": cost_center,
                    }
                ],
                mine=self.mine,
                project=self.project,
                cost_center=cost_center,
                remarks=_("Mineral Movement {0}").format(self.name),
                source_doctype="Mineral Movement",
                source_name=self.name,
                submit=True,
            )
            self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if self.stock_entry:
            se = frappe.get_doc("Stock Entry", self.stock_entry)
            if se.docstatus == 1:
                se.cancel()
        src = frappe.get_doc("Stockpile", self.source_stockpile)
        dst = frappe.get_doc("Stockpile", self.destination_stockpile)
        grade = flt(self.grade) or flt(dst.weighted_average_grade)
        dst.remove_material(self.dry_quantity)
        src.add_material(self.dry_quantity, grade)

