import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.accounting import get_company_settings, get_default_cost_center
from veritymine.utils.dimensions import inherit_mining_dimensions
from veritymine.utils.inventory import create_mining_stock_entry, get_or_create_mineral_batch
from veritymine.utils.security import validate_mine_hierarchy


class MineralProcessingLog(Document):
    def validate(self):
        inherit_mining_dimensions(self)
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            processing_plant=self.processing_plant,
        )
        # Prevent incompatible simultaneous assignments to the same Tank or Boiler
        if self.resource:
            res_type = frappe.db.get_value("Mining Resource", self.resource, "resource_type")
            if res_type in ("Tank", "Boiler"):
                active = frappe.db.exists(
                    "Mineral Processing Log",
                    {
                        "resource": self.resource,
                        "docstatus": 1,
                        "batch_status": "Partial / WIP Carry-Forward",
                        "name": ["!=", self.name],
                    },
                )
                if active:
                    frappe.throw(
                        _("{0} {1} is currently occupied by active processing batch {2}.").format(
                            res_type, self.resource, active
                        )
                    )
        total_in = 0.0
        for row in self.inputs:
            if flt(row.input_qty) <= 0:
                frappe.throw(_("Input Row {0}: Actual Input Qty must be greater than zero.").format(row.idx))
            row.dry_qty = flt(row.input_qty) * (1.0 - flt(row.moisture_pct) / 100.0)
            total_in += row.dry_qty
        self.total_input_dry_qty = total_in

        total_out = 0.0
        for row in self.outputs:
            if flt(row.output_qty) < 0:
                frappe.throw(_("Output Row {0}: Output Qty cannot be negative.").format(row.idx))
            total_out += flt(row.output_qty)
        self.total_output_qty = total_out

        if self.ownership_mode == "Third-Party Custody" and not self.custody_receipt:
            frappe.throw(_("Mineral Custody Receipt is required for Third-Party Custody processing."))

        self.total_stage_cost = (
            flt(self.labour_cost)
            + flt(self.fuel_cost)
            + flt(self.equipment_cost)
            + flt(self.consumables_cost)
            + flt(self.processing_cost)
        )

    def on_submit(self):
        # Update Stockpile balances
        for row in self.inputs:
            if row.stockpile:
                sp = frappe.get_doc("Stockpile", row.stockpile)
                sp.remove_material(row.dry_qty)
        for row in self.outputs:
            if row.stockpile and flt(row.output_qty) > 0:
                sp = frappe.get_doc("Stockpile", row.stockpile)
                sp.add_material(row.output_qty, row.output_grade)

        # Native Stock Entry ONLY for Company-Owned processing (never for Third-Party Custody)
        if self.ownership_mode == "Company-Owned":
            self._post_company_stock_entry()

        self._sync_resource_availability()

    def on_cancel(self):
        if self.stock_entry:
            se = frappe.get_doc("Stock Entry", self.stock_entry)
            if se.docstatus == 1:
                se.cancel()
        for row in self.outputs:
            if row.stockpile and flt(row.output_qty) > 0:
                sp = frappe.get_doc("Stockpile", row.stockpile)
                sp.remove_material(row.output_qty)
        for row in self.inputs:
            if row.stockpile:
                sp = frappe.get_doc("Stockpile", row.stockpile)
                sp.add_material(row.dry_qty, row.feed_grade)
        self._sync_resource_availability()

    def _sync_resource_availability(self):
        if not self.resource or not frappe.db.exists("Mining Resource", self.resource):
            return
        active_wip = frappe.db.exists(
            "Mineral Processing Log",
            {
                "resource": self.resource,
                "docstatus": 1,
                "batch_status": "Partial / WIP Carry-Forward",
            },
        )
        new_status = "Occupied / Processing" if active_wip else "Available"
        frappe.db.set_value("Mining Resource", self.resource, "availability_status", new_status, update_modified=False)

    def _post_company_stock_entry(self):
        plant = frappe.get_doc("Processing Plant", self.processing_plant)
        cost_center = get_default_cost_center(self.company, self.mine, self.project)
        se_items = []

        for row in self.inputs:
            if not row.item_code:
                continue
            s_wh = row.warehouse or (
                frappe.db.get_value("Stockpile", row.stockpile, "warehouse") if row.stockpile else plant.input_warehouse
            )
            if not s_wh:
                frappe.throw(_("Input Row {0}: Source Warehouse is required for Stock Entry.").format(row.idx))
            se_items.append(
                {
                    "item_code": row.item_code,
                    "qty": flt(row.input_qty),
                    "s_warehouse": s_wh,
                    "batch_no": row.batch_no,
                    "cost_center": cost_center,
                }
            )

        for row in self.outputs:
            if not row.item_code or flt(row.output_qty) <= 0:
                continue
            t_wh = row.warehouse or (
                frappe.db.get_value("Stockpile", row.stockpile, "warehouse") if row.stockpile else plant.output_warehouse
            )
            if not t_wh:
                frappe.throw(_("Output Row {0}: Destination Warehouse is required for Stock Entry.").format(row.idx))
            batch_no = row.batch_no or get_or_create_mineral_batch(
                row.item_code,
                mine=self.mine,
                grade=row.output_grade,
            )
            if not row.batch_no and batch_no:
                row.db_set("batch_no", batch_no)
            is_primary = row.output_type in ("Primary Product", "Intermediate / WIP")
            se_items.append(
                {
                    "item_code": row.item_code,
                    "qty": flt(row.output_qty),
                    "t_warehouse": t_wh,
                    "batch_no": batch_no,
                    "is_finished_item": 1 if is_primary else 0,
                    "allow_zero_valuation_rate": 0 if is_primary else 1,
                    "cost_center": cost_center,
                }
            )

        if se_items and any(i.get("s_warehouse") for i in se_items) and any(i.get("t_warehouse") for i in se_items):
            additional_costs = []
            if flt(self.total_stage_cost) > 0:
                settings = get_company_settings(self.company, throw_if_missing=False)
                clearing_acc = (
                    (settings.production_cost_clearing_account or settings.mine_production_expense_account)
                    if settings
                    else None
                )
                if clearing_acc:
                    additional_costs.append(
                        {
                            "expense_account": clearing_acc,
                            "description": _("Processing Stage Cost ({0})").format(self.processing_stage),
                            "amount": flt(self.total_stage_cost),
                        }
                    )
            se = create_mining_stock_entry(
                company=self.company,
                purpose="Repack",
                posting_date=self.processing_date,
                items=se_items,
                mine=self.mine,
                branch=self.branch,
                business_unit=self.business_unit,
                resource=self.resource,
                project=self.project,
                cost_center=cost_center,
                remarks=_("Mineral Processing Stage {0} ({1})").format(self.processing_stage, self.name),
                source_doctype="Mineral Processing Log",
                source_name=self.name,
                additional_costs=additional_costs,
                submit=True,
            )
            self.db_set("stock_entry", se.name)

