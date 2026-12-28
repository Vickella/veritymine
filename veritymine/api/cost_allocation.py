"""Controlled shared-cost allocation onto Mining Resources without double-counting."""

import json

import frappe
from frappe import _
from frappe.utils import flt, nowdate
from veritymine.utils.accounting import get_default_cost_center
from veritymine.utils.security import require_roles


@frappe.whitelist()
def allocate_shared_cost(
    company,
    expense_account,
    allocations,
    posting_date=None,
    source_branch=None,
    source_business_unit=None,
    source_mine=None,
    allocation_basis="Approved Percentage",
    source_voucher=None,
    remarks=None,
):
    """Reclass a shared expense across target Mining Resources via a balanced Journal Entry.

    Debits each target resource on `expense_account` (with its resource/branch/business_unit/mine)
    and credits `expense_account` on the unallocated source dimension so net company expense is unchanged.
    """
    require_roles(["Mining Administrator", "Mining Accountant"], _("allocating shared mining costs"))

    if isinstance(allocations, str):
        allocations = json.loads(allocations)

    if not allocations:
        frappe.throw(_("At least one target resource allocation is required."))

    posting_date = posting_date or nowdate()
    cost_center = get_default_cost_center(company, source_mine)

    acc_company = frappe.db.get_value("Account", expense_account, "company")
    if acc_company != company:
        frappe.throw(_("Expense Account {0} does not belong to Company {1}.").format(expense_account, company))

    source_limit = None
    if source_voucher:
        # Prevent repeated allocation of the same source voucher
        already = frappe.db.sql(
            """
            SELECT name FROM `tabJournal Entry`
            WHERE company = %s AND docstatus = 1 AND user_remark LIKE %s
            LIMIT 1
            """,
            (company, f"%Source: {source_voucher}%"),
        )
        if already:
            frappe.throw(
                _("Source voucher {0} has already been allocated in Journal Entry {1}. Cancel that entry before re-allocating.").format(
                    source_voucher, already[0][0]
                )
            )
        for src_dt in ("Purchase Invoice", "Journal Entry"):
            if frappe.db.exists(src_dt, source_voucher):
                src = frappe.db.get_value(src_dt, source_voucher, ["company", "docstatus"], as_dict=True)
                if src.company != company:
                    frappe.throw(_("Source voucher {0} belongs to {1}, not {2}.").format(source_voucher, src.company, company))
                if src.docstatus != 1:
                    frappe.throw(_("Source voucher {0} must be submitted before allocation.").format(source_voucher))
                if src_dt == "Purchase Invoice":
                    source_limit = flt(frappe.db.get_value("Purchase Invoice", source_voucher, "base_net_total"))
                break

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Journal Entry"
    je.company = company
    je.posting_date = posting_date
    basis_note = f"Shared Cost Allocation ({allocation_basis})"
    if source_voucher:
        basis_note += f" | Source: {source_voucher}"
    if remarks:
        basis_note += f" | {remarks}"
    je.user_remark = basis_note

    total_allocated = 0.0
    for row in allocations:
        res = row.get("resource")
        amt = flt(row.get("amount"))
        if not res or amt <= 0:
            frappe.throw(_("Each allocation row requires a valid Resource and positive amount."))
        rvals = frappe.db.get_value(
            "Mining Resource",
            res,
            ["company", "owning_branch", "business_unit", "mine"],
            as_dict=True,
        )
        if not rvals:
            frappe.throw(_("Mining Resource {0} does not exist.").format(res))
        if rvals.company != company:
            frappe.throw(_("Mining Resource {0} belongs to {1}, not {2}.").format(res, rvals.company, company))

        line = {
            "account": expense_account,
            "debit_in_account_currency": amt,
            "cost_center": cost_center,
            "resource": res,
            "branch": row.get("branch") or rvals.owning_branch or source_branch,
            "business_unit": row.get("business_unit") or rvals.business_unit or source_business_unit,
            "mine": row.get("mine") or rvals.mine or source_mine,
        }
        je.append("accounts", line)
        total_allocated += amt

    if source_limit is not None and total_allocated > source_limit + 0.01:
        frappe.throw(
            _("Total allocated amount ({0}) exceeds source voucher {1} net total ({2}).").format(
                total_allocated, source_voucher, source_limit
            )
        )

    # Credit the unallocated source dimension so net company expense is never doubled
    credit_line = {
        "account": expense_account,
        "credit_in_account_currency": total_allocated,
        "cost_center": cost_center,
    }
    if source_branch:
        credit_line["branch"] = source_branch
    if source_business_unit:
        credit_line["business_unit"] = source_business_unit
    if source_mine:
        credit_line["mine"] = source_mine
    je.append("accounts", credit_line)

    je.insert()
    je.submit()
    return je.name
