import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.accounting import get_default_cost_center
from veritymine.utils.inventory import create_mining_stock_entry
from veritymine.utils.security import validate_mine_hierarchy


class EquipmentOperationLog(Document):
    def validate(self):
        validate_mine_hierarchy(company=self.company, mine=self.mine, project=self.project)
        if flt(self.closing_meter) < flt(self.opening_meter):
            frappe.throw(_("Closing Meter cannot be less than Opening Meter."))
        self.operating_units = flt(self.closing_meter) - flt(self.opening_meter)

        # Prevent duplicate overlapping usage for the same equipment, date, and shift
        dup = frappe.db.exists(
            "Equipment Operation Log",
            {
                "equipment": self.equipment,
                "operation_date": self.operation_date,
                "shift": self.shift,
                "docstatus": 1,
                "name": ["!=", self.name],
            },
        )
        if dup:
            frappe.throw(
                _("Equipment {0} already has a submitted Operation Log ({1}) for {2} ({3}).").format(
                    self.equipment, dup, self.operation_date, self.shift
                )
            )

    def on_submit(self):
        eq = frappe.get_doc("Equipment Register", self.equipment)
        if eq.meter_type == "Odometer":
            eq.db_set("current_odometer", flt(self.closing_meter))
        else:
            eq.db_set("current_hour_meter", flt(self.closing_meter))

        if flt(self.fuel_issued_qty) > 0:
            if not self.fuel_item or not self.fuel_warehouse:
                frappe.throw(_("Fuel Item and Fuel Warehouse are required when Fuel Issued Qty > 0."))
            cost_center = get_default_cost_center(self.company, self.mine, self.project)
            se = create_mining_stock_entry(
                company=self.company,
                purpose="Material Issue",
                posting_date=self.operation_date,
                items=[
                    {
                        "item_code": self.fuel_item,
                        "qty": flt(self.fuel_issued_qty),
                        "s_warehouse": self.fuel_warehouse,
                        "cost_center": cost_center,
                    }
                ],
                mine=self.mine,
                project=self.project,
                cost_center=cost_center,
                remarks=_("Fuel issued to Equipment {0} ({1})").format(self.equipment, self.name),
                source_doctype="Equipment Operation Log",
                source_name=self.name,
                submit=True,
            )
            self.db_set("fuel_stock_entry", se.name)

    def on_cancel(self):
        if self.fuel_stock_entry:
            se = frappe.get_doc("Stock Entry", self.fuel_stock_entry)
            if se.docstatus == 1:
                se.cancel()

