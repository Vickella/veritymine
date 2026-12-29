import frappe
from frappe import _
from frappe.model.document import Document
from veritymine.setup.workspace_config import (
    _apply_rules_to_workspaces,
    adapt_veritymine_workspace_to_business_models,
)


class VerityMineSettings(Document):
    def validate(self):
        seen_companies = set()
        for row in self.get("company_configurations") or []:
            if not row.company:
                frappe.throw(_("Company is required in Company Configurations."))
            if row.company in seen_companies:
                frappe.throw(_("Duplicate Company Configuration for {0}.").format(row.company))
            seen_companies.add(row.company)
            if row.default_cost_center:
                cc_co = frappe.db.get_value("Cost Center", row.default_cost_center, "company")
                if cc_co and cc_co != row.company:
                    frappe.throw(_("Cost Center {0} belongs to {1}, not {2}.").format(row.default_cost_center, cc_co, row.company))

    def on_update(self):
        if self.enable_mining_workspace_profile and self.workspace_visibility_rules:
            _apply_rules_to_workspaces(self.workspace_visibility_rules)
        adapt_veritymine_workspace_to_business_models(self)


@frappe.whitelist()
def get_enabled_business_models():
    """Return enabled business model flags for client-side conditional visibility."""
    doc = frappe.get_cached_doc("VerityMine Settings")
    return {
        "own_mining": bool(doc.enable_own_mining),
        "equipment_hire": bool(doc.enable_equipment_hire),
        "consumables_trading": bool(doc.enable_consumables_trading),
        "contract_mining": bool(doc.enable_contract_mining),
        "third_party_processing": bool(doc.enable_third_party_processing),
        "mineral_trading": bool(doc.enable_mineral_trading),
        "mining_support_recovery": bool(doc.enable_mining_support_recovery),
        "agency_settlement": bool(doc.enable_agency_settlement),
    }
