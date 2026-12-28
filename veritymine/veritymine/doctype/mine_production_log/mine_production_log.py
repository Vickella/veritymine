import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.accounting import get_default_cost_center
from veritymine.utils.dimensions import inherit_mining_dimensions
from veritymine.utils.inventory import create_mining_stock_entry, get_or_create_mineral_batch
from veritymine.utils.security import validate_mine_hierarchy


class MineProductionLog(Document):
    def validate(self):
        inherit_mining_dimensions(self)
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            working_area=self.working_area,
            stockpile=self.destination_stockpile,
        )
        for qty_field in (
            "planned_quantity",
            "estimated_quantity",
            "weighed_quantity",
            "accepted_quantity",
            "waste_quantity",
        ):
            if flt(self.get(qty_field)) < 0:
                frappe.throw(_("{0} cannot be negative.").format(self.meta.get_label(qty_field)))
        if flt(self.moisture_pct) < 0 or flt(self.moisture_pct) >= 100:
            frappe.throw(_("Moisture (%) must be between 0 and 99.99."))

        base_qty = flt(self.weighed_quantity) or flt(self.accepted_quantity) or flt(self.estimated_quantity)
        self.dry_quantity = base_qty * (1.0 - flt(self.moisture_pct) / 100.0)

        for row in self.output_lines:
            if flt(row.accepted_qty) < 0:
                frappe.throw(_("Row {0}: Accepted Qty cannot be negative.").format(row.idx))
            row_base = flt(row.weighed_qty) or flt(row.accepted_qty) or flt(row.estimated_qty)
            row.dry_qty = row_base * (1.0 - flt(row.moisture_pct) / 100.0)

    def on_submit(self):
        if self.approval_status != "Approved":
            frappe.throw(_("Only Approved production logs can be submitted."))

        if self.recognise_inventory:
            self._recognise_production_inventory()

        self._update_production_plan(add=True)

    def on_cancel(self):
        if self.stock_entry:
            se = frappe.get_doc("Stock Entry", self.stock_entry)
            if se.docstatus == 1:
                se.cancel()
        if self.destination_stockpile and flt(self.dry_quantity) > 0:
            sp = frappe.get_doc("Stockpile", self.destination_stockpile)
            sp.remove_material(self.dry_quantity)
        self._update_production_plan(add=False)

    def _recognise_production_inventory(self):
        if self.stock_entry:
            frappe.throw(_("Production inventory has already been recognised in Stock Entry {0}.").format(self.stock_entry))

        # Check if a Weighbridge Ticket already triggered recognition for this log
        existing_se = frappe.db.get_value(
            "Stock Entry",
            {"custom_source_doctype": "Mine Production Log", "custom_source_document": self.name, "docstatus": 1},
            "name",
        )
        if existing_se:
            frappe.throw(_("Duplicate production recognition prevented: Stock Entry {0} already exists.").format(existing_se))

        items_to_post = []
        cost_center = get_default_cost_center(self.company, self.mine, self.project)

        if self.output_lines:
            for row in self.output_lines:
                qty = flt(row.accepted_qty)
                if qty <= 0:
                    continue
                stockpile = row.stockpile or self.destination_stockpile
                if not stockpile:
                    frappe.throw(_("Row {0}: Destination Stockpile is required for inventory recognition.").format(row.idx))
                sp = frappe.get_doc("Stockpile", stockpile)
                if sp.ownership_type == "Third-Party Custody":
                    frappe.throw(_("Cannot recognise third-party custody Stockpile {0} as company inventory.").format(sp.name))
                item_code = row.item_code or self._resolve_ore_item(row.mineral)
                batch_no = row.batch_no or get_or_create_mineral_batch(
                    item_code,
                    mine=self.mine,
                    mineral=row.mineral,
                    grade=row.estimated_grade or self.estimated_grade,
                    moisture=row.moisture_pct or self.moisture_pct,
                )
                items_to_post.append(
                    {
                        "item_code": item_code,
                        "qty": qty,
                        "t_warehouse": sp.warehouse,
                        "batch_no": batch_no,
                        "basic_rate": flt(self.unit_production_cost),
                        "allow_zero_valuation_rate": 1 if flt(self.unit_production_cost) == 0 else 0,
                        "cost_center": cost_center,
                    }
                )
                sp.add_material(row.dry_qty or qty, row.estimated_grade or self.estimated_grade)
        elif flt(self.accepted_quantity) > 0:
            if not self.destination_stockpile:
                frappe.throw(_("Destination Stockpile is required to recognise production inventory."))
            sp = frappe.get_doc("Stockpile", self.destination_stockpile)
            if sp.ownership_type == "Third-Party Custody":
                frappe.throw(_("Cannot recognise third-party custody Stockpile {0} as company inventory.").format(sp.name))
            item_code = self._resolve_ore_item(self.mineral)
            batch_no = get_or_create_mineral_batch(
                item_code,
                mine=self.mine,
                mineral=self.mineral,
                grade=self.estimated_grade,
                moisture=self.moisture_pct,
            )
            items_to_post.append(
                {
                    "item_code": item_code,
                    "qty": flt(self.accepted_quantity),
                    "t_warehouse": sp.warehouse,
                    "batch_no": batch_no,
                    "basic_rate": flt(self.unit_production_cost),
                    "allow_zero_valuation_rate": 1 if flt(self.unit_production_cost) == 0 else 0,
                    "cost_center": cost_center,
                }
            )
            sp.add_material(self.dry_quantity or self.accepted_quantity, self.estimated_grade)

        if items_to_post:
            se = create_mining_stock_entry(
                company=self.company,
                purpose="Material Receipt",
                posting_date=self.production_date,
                items=items_to_post,
                mine=self.mine,
                branch=self.branch,
                business_unit=self.business_unit,
                resource=self.resource,
                project=self.project,
                cost_center=cost_center,
                remarks=_("Ore production recognised from {0}").format(self.name),
                source_doctype="Mine Production Log",
                source_name=self.name,
                submit=True,
            )
            self.db_set("stock_entry", se.name)

    def _resolve_ore_item(self, mineral_name):
        mineral = frappe.get_doc("Mineral", mineral_name)
        item_code = mineral.get_item_for_classification("Run-of-Mine Ore")
        if not item_code:
            frappe.throw(
                _("No Run-of-Mine Ore Item mapped on Mineral {0}. Please activate or map an Item first.").format(
                    mineral_name
                )
            )
        return item_code

    def _update_production_plan(self, add=True):
        if not self.production_plan:
            return
        plan = frappe.get_doc("Mine Production Plan", self.production_plan)
        delta = flt(self.accepted_quantity) if add else -flt(self.accepted_quantity)
        new_actual = max(0.0, flt(plan.actual_ore_tonnes) + delta)
        plan.db_set("actual_ore_tonnes", new_actual)
        plan.db_set("variance_tonnes", new_actual - flt(plan.target_ore_tonnes))

