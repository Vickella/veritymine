"""Optional extension points for VerityCore ecosystem and external hardware/lab adapters.

VerityMine runs standalone on Frappe v15 + ERPNext v15 without requiring any of these integrations.
"""

import frappe
from frappe import _


def get_verity_ai_context(company=None, mine=None):
    """Hook for VerityAI to query high-level mining operational context."""
    return {
        "app": "veritymine",
        "company": company,
        "mine": mine,
        "installed": "verity_ai" in frappe.get_installed_apps(),
    }


def get_verity_guard_audit_hooks():
    """Hook for VerityGuard security/audit integration."""
    return {
        "sensitive_doctypes": [
            "Mineral Settlement",
            "Mineral Custody Receipt",
            "Mining Support Agreement",
            "Weighbridge Ticket",
        ],
        "installed": "verityguard" in frappe.get_installed_apps(),
    }


def get_verity_tax_hooks():
    """Hook for VerityTax statutory reporting integration."""
    return {"installed": "veritytax" in frappe.get_installed_apps()}


def get_verity_payroll_hooks():
    """Hook for VerityPayroll labour cost allocation integration."""
    return {"installed": "verity_payroll" in frappe.get_installed_apps()}


@frappe.whitelist()
def receive_weighbridge_reading(ticket_no=None, scale_reference=None, gross_weight=0, tare_weight=0):
    """Documented test/integration adapter interface for authenticated weighbridge hardware.

    Requires Weighbridge Operator or Mining Administrator role.
    """
    from veritymine.utils.security import require_roles

    require_roles(["Weighbridge Operator", "Mining Administrator"], _("weighbridge hardware integration"))
    return {
        "status": "adapter_ready",
        "mode": "manual_or_authenticated_adapter",
        "ticket_no": ticket_no,
        "scale_reference": scale_reference,
        "net_weight": float(gross_weight or 0) - float(tare_weight or 0),
    }

