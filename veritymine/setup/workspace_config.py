"""Automatic, idempotent, reversible Workspace Visibility management for VerityMine."""

import frappe
from frappe import _
from veritymine.utils.security import require_roles

RETAIN_WORKSPACE_NAMES = {
    "Home",
    "VerityMine",
    "Accounting",
    "Financial Reports",
    "Payables",
    "Receivables",
    "Buying",
    "Selling",
    "Stock",
    "Stock Management",
    "Assets",
    "Fixed Assets",
    "Manufacturing",
    "Projects",
    "CRM",
    "Users",
    "Support",
    "Quality",
    "Quality Management",
    "VerityLogistics",
    "VerityLogistics Fleet",
    "VerityLogistics Freight",
    "VerityHotel",
    "POSNext",
    "VerityPOS",
    "Cash Book",
    "Verity Payroll",
    "Fiscalisation",
    "Frappe Fiscalisation",
    "Verity AI",
    "VerityAI",
    "VerityGuard",
    "VerityTax",
    "BI Analytics",
    "Insights",
}

RETAIN_MODULES = {
    "VerityMine",
    "VerityLogistics",
    "VerityHotel",
    "POS Next",
    "Cash Book",
    "Cah Book",
    "Financial Reports",
    "Accounts",
    "Buying",
    "Selling",
    "Stock",
    "Assets",
    "Manufacturing",
    "Projects",
    "CRM",
    "Support",
    "Quality Management",
    "Verity Payroll",
    "VerityTax",
    "VerityGuard",
    "Verity AI",
    "Frappe Fiscalisation",
    "Insights",
}

HIDE_WORKSPACE_NAMES = {
    "Build",
    "Tools",
    "ERPNext Integrations",
    "Frappe Integrations",
    "Integrations",
    "Website",
    "Retail",
    "Agriculture",
    "Education",
    "Healthcare",
    "Non-Profit",
    "Non Profit",
    "Hospitality",
    "Loan Management",
    "Lending",
    "ERPNext Settings",
    "Welcome Workspace",
}

HIDE_MODULES = {
    "Automation",
    "ERPNext Integrations",
    "Integrations",
    "Website",
    "Retail",
    "Agriculture",
    "Education",
    "Healthcare",
    "Non Profit",
    "Hospitality",
    "Loan Management",
    "Lending",
}


def classify_workspace(ws):
    """Determine default Retain/Hide action by inspecting actual Workspace name, title, module, and parent."""
    name = (ws.name or "").strip()
    title = (ws.title or "").strip()
    module = (ws.module or "").strip()
    parent = (ws.parent_page or "").strip()

    if name in HIDE_WORKSPACE_NAMES or title in HIDE_WORKSPACE_NAMES or module in HIDE_MODULES:
        return "Hide"

    if (
        name in RETAIN_WORKSPACE_NAMES
        or title in RETAIN_WORKSPACE_NAMES
        or module in RETAIN_MODULES
        or parent in RETAIN_WORKSPACE_NAMES
    ):
        return "Retain"

    # Special case: Core module has Users (retain) and Build (hide)
    if module == "Core" and name in ("Users",):
        return "Retain"
    if module == "Setup" and name in ("Home",):
        return "Retain"

    # Hide other unrelated industry-specific or technical workspaces by default
    return "Hide"


def apply_default_workspace_profile(force_reset=False):
    """Idempotently sync installed public workspaces and apply Mining Workspace Profile.

    - On first install or force_reset=True: populates default Retain/Hide rules and applies them.
    - On subsequent migrations: preserves existing administrator customisations in VerityMine Settings,
      only appending any newly discovered workspaces.
    """
    if not frappe.db.exists("DocType", "VerityMine Settings"):
        return

    settings = frappe.get_doc("VerityMine Settings")
    public_workspaces = frappe.get_all(
        "Workspace",
        filters={"public": 1},
        fields=["name", "title", "module", "parent_page", "is_hidden"],
        order_by="name asc",
    )

    if force_reset:
        # Preserve original pre-VerityMine hidden state if already recorded
        prev_map = {r.workspace: r.previous_is_hidden for r in settings.workspace_visibility_rules}
        settings.set("workspace_visibility_rules", [])
        for ws in public_workspaces:
            settings.append(
                "workspace_visibility_rules",
                {
                    "workspace": ws.name,
                    "workspace_title": ws.title,
                    "module_name": ws.module,
                    "action": classify_workspace(ws),
                    "previous_is_hidden": prev_map.get(ws.name, ws.is_hidden),
                },
            )
        settings.enable_mining_workspace_profile = 1
        settings.workspace_profile_applied = 1
        settings.save(ignore_permissions=True)
    else:
        existing_workspaces = {r.workspace for r in settings.workspace_visibility_rules}
        added = False
        for ws in public_workspaces:
            if ws.name not in existing_workspaces:
                settings.append(
                    "workspace_visibility_rules",
                    {
                        "workspace": ws.name,
                        "workspace_title": ws.title,
                        "module_name": ws.module,
                        "action": classify_workspace(ws),
                        "previous_is_hidden": ws.is_hidden,
                    },
                )
                added = True
        if not settings.workspace_profile_applied:
            settings.workspace_profile_applied = 1
            added = True
        if added:
            settings.save(ignore_permissions=True)

    if settings.enable_mining_workspace_profile:
        _apply_rules_to_workspaces(settings.workspace_visibility_rules)
    ensure_redesigned_workspace()
    adapt_veritymine_workspace_to_business_models(settings)


def ensure_redesigned_workspace():
    """Idempotently ensure the VerityMine Workspace in DB matches the redesigned Phase V layout."""
    import json
    import os

    if not frappe.db.exists("Workspace", "VerityMine"):
        return
    ws_path = frappe.get_app_path("veritymine", "veritymine", "workspace", "veritymine", "veritymine.json")
    if not os.path.exists(ws_path):
        return
    with open(ws_path, encoding="utf-8") as f:
        data = json.load(f)

    cur_content = frappe.db.get_value("Workspace", "VerityMine", "content") or ""
    if "VerityMine Dashboard" in cur_content and "Mining Supplies & Inventory" in cur_content:
        return

    ws = frappe.get_doc("Workspace", "VerityMine")
    ws.content = data.get("content")
    ws.charts = []
    ws.set("number_cards", data.get("number_cards", []))
    ws.set("shortcuts", data.get("shortcuts", []))
    ws.set("links", data.get("links", []))
    ws.save(ignore_permissions=True)
    frappe.clear_cache()


def adapt_veritymine_workspace_to_business_models(settings=None):
    """Show/hide VerityMine workspace links based on enabled business models in VerityMine Settings."""
    if not frappe.db.exists("Workspace", "VerityMine"):
        return
    if settings is None:
        settings = frappe.get_cached_doc("VerityMine Settings")

    ws = frappe.get_doc("Workspace", "VerityMine")
    hidden_sections = set()
    if not settings.enable_own_mining and not settings.enable_contract_mining:
        hidden_sections.add("Mining Operations")
    if not settings.enable_mineral_processing if hasattr(settings, "enable_mineral_processing") else (not settings.enable_own_mining and not settings.enable_third_party_processing and not settings.enable_mineral_trading):
        hidden_sections.add("Mineral Processing")
    if not settings.enable_equipment_hire:
        hidden_sections.add("Resources & Equipment Hire")
    if not settings.enable_consumables_trading and not settings.enable_own_mining:
        hidden_sections.add("Mining Supplies & Inventory")
    if not settings.enable_mineral_trading and not settings.enable_own_mining and not settings.enable_agency_settlement:
        hidden_sections.add("Gold Sales & Custody")
    if not settings.enable_mining_support_recovery and not settings.enable_agency_settlement and not settings.enable_mineral_trading:
        hidden_sections.add("Mining Support & Settlements")

    current_card = None
    changed = False
    for link in ws.links:
        if link.type == "Card Break":
            current_card = link.label
        target_hidden = 1 if current_card in hidden_sections else 0
        if int(link.hidden or 0) != target_hidden:
            link.hidden = target_hidden
            changed = True

    if changed:
        ws.save(ignore_permissions=True)
        frappe.clear_cache()


def _apply_rules_to_workspaces(rules):
    changed = False
    for rule in rules:
        if not frappe.db.exists("Workspace", rule.workspace):
            continue
        target_hidden = 1 if rule.action == "Hide" else 0
        current_hidden = frappe.db.get_value("Workspace", rule.workspace, "is_hidden")
        if int(current_hidden or 0) != target_hidden:
            frappe.db.set_value("Workspace", rule.workspace, "is_hidden", target_hidden, update_modified=False)
            changed = True
    if changed:
        frappe.clear_cache()


@frappe.whitelist()
def manage_workspace_visibility():
    """Sync newly installed workspaces and apply VerityMine Settings workspace visibility rules."""
    require_roles(["Mining Administrator"], _("managing workspace visibility"))
    settings = frappe.get_doc("VerityMine Settings")
    if not settings.enable_mining_workspace_profile:
        settings.enable_mining_workspace_profile = 1
        settings.save(ignore_permissions=True)
    apply_default_workspace_profile(force_reset=False)
    frappe.clear_cache()
    return {"status": "applied", "count": len(settings.workspace_visibility_rules)}


@frappe.whitelist()
def restore_default_workspace_visibility():
    """Restore all workspaces to their original pre-VerityMine visibility state."""
    require_roles(["Mining Administrator"], _("restoring default workspace visibility"))
    settings = frappe.get_doc("VerityMine Settings")
    for rule in settings.workspace_visibility_rules:
        if frappe.db.exists("Workspace", rule.workspace):
            frappe.db.set_value(
                "Workspace",
                rule.workspace,
                "is_hidden",
                int(rule.previous_is_hidden or 0),
                update_modified=False,
            )
    settings.enable_mining_workspace_profile = 0
    settings.save(ignore_permissions=True)
    frappe.clear_cache()
    return {"status": "restored"}
