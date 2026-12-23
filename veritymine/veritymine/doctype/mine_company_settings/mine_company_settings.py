import frappe
from frappe import _
from frappe.model.document import Document
from veritymine.utils.accounting import validate_account_company_and_type


class MineCompanySettings(Document):
    def validate(self):
        self._validate_warehouses()
        self._validate_accounts()
        if self.default_cost_center:
            cc_company = frappe.db.get_value("Cost Center", self.default_cost_center, "company")
            if cc_company != self.company:
                frappe.throw(
                    _("Cost Center {0} belongs to company {1}, not {2}.").format(
                        self.default_cost_center, cc_company, self.company
                    )
                )

    def _validate_warehouses(self):
        wh_fields = [
            "default_ore_warehouse",
            "default_wip_warehouse",
            "default_finished_mineral_warehouse",
            "default_consumables_warehouse",
            "default_fuel_warehouse",
            "third_party_custody_warehouse",
        ]
        for field in wh_fields:
            wh = self.get(field)
            if wh:
                wh_company = frappe.db.get_value("Warehouse", wh, "company")
                if wh_company != self.company:
                    frappe.throw(
                        _("Warehouse {0} belongs to company {1}, not {2}.").format(
                            wh, wh_company, self.company
                        )
                    )

    def _validate_accounts(self):
        account_rules = {
            "ore_inventory_account": (["Asset"], None),
            "processing_wip_account": (["Asset"], None),
            "finished_mineral_inventory_account": (["Asset"], None),
            "production_cost_clearing_account": (["Asset", "Liability", "Expense"], None),
            "mine_production_expense_account": (["Expense"], None),
            "cost_of_mineral_sales_account": (["Expense"], None),
            "mineral_sales_account": (["Income"], None),
            "equipment_hire_revenue_account": (["Income"], None),
            "processing_revenue_account": (["Income"], None),
            "agency_commission_revenue_account": (["Income"], None),
            "miner_proceeds_payable_account": (["Liability"], None),
            "rental_security_deposit_account": (["Liability"], None),
            "settlement_clearing_account": (["Asset", "Liability"], None),
            "royalties_payable_account": (["Liability"], None),
            "royalties_expense_account": (["Expense"], None),
        }
        for field, (root_types, acc_types) in account_rules.items():
            acc = self.get(field)
            if acc:
                validate_account_company_and_type(acc, self.company, root_types, acc_types)

