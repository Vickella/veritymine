import frappe
from frappe import _

VERITYMINE_ROLES = [
    "Mining Administrator",
    "Mine Manager",
    "Mining Supervisor",
    "Production Operator",
    "Processing Plant Manager",
    "Processing Operator",
    "Geologist / Laboratory Officer",
    "Weighbridge Operator",
    "Equipment Manager",
    "Equipment Hire Officer",
    "Stores Officer",
    "Mining Sales Officer",
    "Settlement Officer",
    "Safety and Compliance Officer",
    "Mining Accountant",
    "Mining Auditor",
    "Mining Viewer",
]


def require_roles(allowed_roles, action_label=None):
    """Ensure the current user holds System Manager or one of the allowed VerityMine roles."""
    user_roles = set(frappe.get_roles(frappe.session.user))
    if "System Manager" in user_roles or "Administrator" in user_roles:
        return
    if not user_roles.intersection(set(allowed_roles)):
        label = action_label or _("this operation")
        frappe.throw(
            _("You do not have permission to perform {0}. Required roles: {1}").format(
                label, ", ".join(allowed_roles)
            ),
            frappe.PermissionError,
        )


def assert_same_company(company, checks):
    """Validate that all referenced records belong to the specified company.

    checks: iterable of (label, doctype, docname)
    """
    if not company:
        frappe.throw(_("Company is required."))
    for label, doctype, docname in checks:
        if not docname:
            continue
        doc_company = frappe.db.get_value(doctype, docname, "company")
        if doc_company and doc_company != company:
            frappe.throw(
                _("{0} {1} belongs to company {2}, expected {3}.").format(
                    label, docname, doc_company, company
                )
            )


def validate_mine_hierarchy(
    company=None,
    mine=None,
    mining_claim=None,
    project=None,
    working_area=None,
    stockpile=None,
    processing_plant=None,
):
    """Enforce Company -> Mine -> Claim / Project -> Working Area / Stockpile / Plant hierarchy."""
    if mine and company:
        mine_company = frappe.db.get_value("Mine", mine, "company")
        if mine_company and mine_company != company:
            frappe.throw(
                _("Mine {0} belongs to company {1}, not {2}.").format(
                    mine, mine_company, company
                )
            )

    if mining_claim:
        claim_vals = frappe.db.get_value(
            "Mining Claim", mining_claim, ["company", "mine"], as_dict=True
        )
        if claim_vals:
            if company and claim_vals.company != company:
                frappe.throw(
                    _("Mining Claim {0} belongs to company {1}, not {2}.").format(
                        mining_claim, claim_vals.company, company
                    )
                )
            if mine and claim_vals.mine and claim_vals.mine != mine:
                frappe.throw(
                    _("Mining Claim {0} belongs to Mine {1}, not {2}.").format(
                        mining_claim, claim_vals.mine, mine
                    )
                )

    if project:
        proj_vals = frappe.db.get_value(
            "Project", project, ["company", "custom_mine"], as_dict=True
        )
        if proj_vals:
            if company and proj_vals.company and proj_vals.company != company:
                frappe.throw(
                    _("Project {0} belongs to company {1}, not {2}.").format(
                        project, proj_vals.company, company
                    )
                )
            if mine and proj_vals.custom_mine and proj_vals.custom_mine != mine:
                frappe.throw(
                    _("Project {0} is linked to Mine {1}, not {2}.").format(
                        project, proj_vals.custom_mine, mine
                    )
                )

    if working_area:
        wa_vals = frappe.db.get_value(
            "Mine Working Area", working_area, ["company", "mine"], as_dict=True
        )
        if wa_vals:
            if company and wa_vals.company != company:
                frappe.throw(
                    _("Working Area {0} belongs to company {1}, not {2}.").format(
                        working_area, wa_vals.company, company
                    )
                )
            if mine and wa_vals.mine != mine:
                frappe.throw(
                    _("Working Area {0} belongs to Mine {1}, not {2}.").format(
                        working_area, wa_vals.mine, mine
                    )
                )

    if stockpile:
        sp_vals = frappe.db.get_value(
            "Stockpile", stockpile, ["company", "mine"], as_dict=True
        )
        if sp_vals:
            if company and sp_vals.company != company:
                frappe.throw(
                    _("Stockpile {0} belongs to company {1}, not {2}.").format(
                        stockpile, sp_vals.company, company
                    )
                )
            if mine and sp_vals.mine and sp_vals.mine != mine:
                frappe.throw(
                    _("Stockpile {0} belongs to Mine {1}, not {2}.").format(
                        stockpile, sp_vals.mine, mine
                    )
                )

    if processing_plant:
        pl_vals = frappe.db.get_value(
            "Processing Plant", processing_plant, ["company", "mine"], as_dict=True
        )
        if pl_vals:
            if company and pl_vals.company != company:
                frappe.throw(
                    _("Processing Plant {0} belongs to company {1}, not {2}.").format(
                        processing_plant, pl_vals.company, company
                    )
                )
            if mine and pl_vals.mine and pl_vals.mine != mine:
                frappe.throw(
                    _("Processing Plant {0} belongs to Mine {1}, not {2}.").format(
                        processing_plant, pl_vals.mine, mine
                    )
                )

