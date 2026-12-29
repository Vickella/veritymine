import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate
from erpnext.setup.utils import get_exchange_rate


def get_company_settings(company, throw_if_missing=True):
    """Fetch company-specific configuration from consolidated VerityMine Settings."""
    if not company:
        if throw_if_missing:
            frappe.throw(_("Company is required to load VerityMine Settings."))
        return None
    vms = frappe.get_cached_doc("VerityMine Settings")
    for row in vms.get("company_configurations") or []:
        if row.company == company:
            return row
    # Pre-patch fallback if Mine Company Settings still exists
    if frappe.db.exists("DocType", "Mine Company Settings") and frappe.db.exists("Mine Company Settings", company):
        return frappe.get_cached_doc("Mine Company Settings", company)
    if throw_if_missing:
        frappe.throw(
            _("Company Configuration not found for {0} in VerityMine Settings. Please run Provision Company Defaults first.").format(
                company
            )
        )
    return None


def get_company_currency(company):
    return frappe.get_cached_value("Company", company, "default_currency")


def get_validated_exchange_rate(from_currency, to_currency, transaction_date=None, provided_rate=None):
    """Return validated exchange rate between two currencies."""
    if not from_currency or not to_currency or from_currency == to_currency:
        return 1.0
    rate = flt(provided_rate)
    if rate > 0:
        return rate
    tx_date = getdate(transaction_date or nowdate())
    rate = flt(get_exchange_rate(from_currency, to_currency, tx_date))
    if rate <= 0:
        frappe.throw(
            _("Could not determine a valid exchange rate from {0} to {1} on {2}.").format(
                from_currency, to_currency, tx_date
            )
        )
    return rate


def validate_account_company_and_type(account, company, expected_root_types=None, expected_account_types=None):
    """Validate that an account exists, belongs to company, and matches expected root/account types."""
    if not account:
        return
    acc = frappe.db.get_value(
        "Account",
        account,
        ["company", "root_type", "account_type", "is_group"],
        as_dict=True,
    )
    if not acc:
        frappe.throw(_("Account {0} does not exist.").format(account))
    if acc.company != company:
        frappe.throw(
            _("Account {0} belongs to company {1}, not {2}.").format(
                account, acc.company, company
            )
        )
    if acc.is_group:
        frappe.throw(_("Account {0} cannot be a group account.").format(account))
    if expected_root_types and acc.root_type not in expected_root_types:
        frappe.throw(
            _("Account {0} has root type {1}; expected one of: {2}.").format(
                account, acc.root_type, ", ".join(expected_root_types)
            )
        )
    if expected_account_types and acc.account_type not in expected_account_types:
        frappe.throw(
            _("Account {0} has account type {1}; expected one of: {2}.").format(
                account, acc.account_type, ", ".join(expected_account_types)
            )
        )


def get_default_cost_center(company, mine=None, project=None):
    """Resolve the most specific cost center from project -> mine -> company settings -> company."""
    if project:
        cc = frappe.db.get_value("Project", project, "cost_center")
        if cc:
            return cc
    if mine:
        cc = frappe.db.get_value("Mine", mine, "default_cost_center")
        if cc:
            return cc
    settings = get_company_settings(company, throw_if_missing=False)
    if settings and settings.default_cost_center:
        return settings.default_cost_center
    return frappe.get_cached_value("Company", company, "cost_center")

