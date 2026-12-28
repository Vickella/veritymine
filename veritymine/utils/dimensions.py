"""Shared Accounting Dimension resolution and propagation for VerityMine & VerityPack."""

import frappe

DIMENSION_FIELDS = ("branch", "business_unit", "mine", "resource")


def inherit_mining_dimensions(doc):
    """Automatically inherit branch, business_unit, mine, and resource from linked masters."""
    # 1. Resolve resource from working_area / processing_plant / equipment if not explicitly set
    if not getattr(doc, "resource", None):
        for src_field, src_dt in (
            ("working_area", "Mine Working Area"),
            ("processing_plant", "Processing Plant"),
            ("equipment", "Equipment Register"),
        ):
            src_name = getattr(doc, src_field, None)
            if src_name and frappe.db.has_column(src_dt, "resource"):
                res = frappe.db.get_value(src_dt, src_name, "resource")
                if res:
                    doc.resource = res
                    break

    # 2. Inherit mine / branch / business_unit from Mining Resource
    res_name = getattr(doc, "resource", None)
    if res_name and frappe.db.exists("Mining Resource", res_name):
        rvals = frappe.db.get_value(
            "Mining Resource", res_name, ["mine", "owning_branch", "business_unit"], as_dict=True
        )
        if rvals:
            if not getattr(doc, "mine", None) and rvals.mine:
                doc.mine = rvals.mine
            if not getattr(doc, "branch", None) and rvals.owning_branch:
                doc.branch = rvals.owning_branch
            if not getattr(doc, "business_unit", None) and rvals.business_unit:
                doc.business_unit = rvals.business_unit

    # 3. Inherit branch / business_unit from Mine
    mine_name = getattr(doc, "mine", None) or getattr(doc, "custom_mine", None)
    if mine_name and frappe.db.exists("Mine", mine_name):
        mvals = frappe.db.get_value("Mine", mine_name, ["branch", "business_unit"], as_dict=True)
        if mvals:
            if not getattr(doc, "branch", None) and mvals.branch and hasattr(doc, "branch"):
                doc.branch = mvals.branch
            if not getattr(doc, "business_unit", None) and mvals.business_unit and hasattr(doc, "business_unit"):
                doc.business_unit = mvals.business_unit

    # 4. Inherit from Mining Support Agreement or Equipment Hire Agreement
    for agr_field, agr_dt in (
        ("support_agreement", "Mining Support Agreement"),
        ("mining_support_agreement", "Mining Support Agreement"),
        ("hire_agreement", "Equipment Hire Agreement"),
    ):
        agr_name = getattr(doc, agr_field, None)
        if agr_name and frappe.db.exists(agr_dt, agr_name):
            cols = [c for c in ("mine", "branch", "business_unit") if frappe.db.has_column(agr_dt, c)]
            if not cols:
                continue
            avals = frappe.db.get_value(agr_dt, agr_name, cols, as_dict=True)
            if avals:
                if hasattr(doc, "mine") and not getattr(doc, "mine", None) and avals.get("mine"):
                    doc.mine = avals.get("mine")
                if hasattr(doc, "branch") and not getattr(doc, "branch", None) and avals.get("branch"):
                    doc.branch = avals.get("branch")
                if hasattr(doc, "business_unit") and not getattr(doc, "business_unit", None) and avals.get("business_unit"):
                    doc.business_unit = avals.get("business_unit")


def apply_dimensions_to_target(target_doc, source_doc=None, overrides=None):
    """Copy available accounting dimensions onto a native ERPNext transaction and its child rows."""
    vals = {}
    for dim in DIMENSION_FIELDS:
        val = (overrides or {}).get(dim)
        if not val and source_doc is not None:
            val = getattr(source_doc, dim, None) or getattr(source_doc, f"custom_{dim}", None)
        if val:
            vals[dim] = val

    for dim, val in vals.items():
        if frappe.db.has_column(target_doc.doctype, dim):
            target_doc.set(dim, val)
        if frappe.db.has_column(target_doc.doctype, f"custom_{dim}"):
            target_doc.set(f"custom_{dim}", val)

    for child_table in ("items", "accounts"):
        rows = target_doc.get(child_table) or []
        for row in rows:
            for dim, val in vals.items():
                if hasattr(row, dim) and not row.get(dim):
                    row.set(dim, val)


def _resolve_from_resource(resource_name):
    if not resource_name or not frappe.db.exists("Mining Resource", resource_name):
        return {}
    rvals = frappe.db.get_value(
        "Mining Resource", resource_name, ["mine", "owning_branch", "business_unit"], as_dict=True
    ) or {}
    return {
        "mine": rvals.get("mine"),
        "branch": rvals.get("owning_branch"),
        "business_unit": rvals.get("business_unit"),
    }


def _resolve_from_mine(mine_name):
    if not mine_name or not frappe.db.exists("Mine", mine_name):
        return {}
    return frappe.db.get_value("Mine", mine_name, ["branch", "business_unit"], as_dict=True) or {}


def propagate_native_mining_dimensions(doc):
    """Inherit and propagate Branch, Business Unit, Mine, and Resource on native ERPNext documents.

    Preserves line-level dimensions (e.g. a multi-resource Purchase Invoice) while filling
    missing dimensions from each row's Resource/Mine first, then from the document header.
    """
    # 1. Header inheritance
    hdr_res = doc.get("resource")
    if hdr_res:
        for dim, val in _resolve_from_resource(hdr_res).items():
            if val and hasattr(doc, dim) and not doc.get(dim):
                doc.set(dim, val)
            if dim == "mine" and val and hasattr(doc, "custom_mine") and not doc.get("custom_mine"):
                doc.set("custom_mine", val)

    hdr_mine = doc.get("mine") or doc.get("custom_mine")
    if hdr_mine:
        if hasattr(doc, "mine") and not doc.get("mine"):
            doc.set("mine", hdr_mine)
        if hasattr(doc, "custom_mine") and not doc.get("custom_mine"):
            doc.set("custom_mine", hdr_mine)
        for dim, val in _resolve_from_mine(hdr_mine).items():
            if val and hasattr(doc, dim) and not doc.get(dim):
                doc.set(dim, val)

    # 2. Line-level inheritance & fallback to header
    hdr_vals = {
        "branch": doc.get("branch"),
        "business_unit": doc.get("business_unit"),
        "mine": doc.get("mine") or doc.get("custom_mine"),
        "resource": doc.get("resource"),
    }

    for child_table in ("items", "accounts", "assets"):
        rows = doc.get(child_table) or []
        for row in rows:
            row_res = row.get("resource")
            if row_res:
                for dim, val in _resolve_from_resource(row_res).items():
                    if val and hasattr(row, dim) and not row.get(dim):
                        row.set(dim, val)
            row_mine = row.get("mine")
            if row_mine:
                for dim, val in _resolve_from_mine(row_mine).items():
                    if val and hasattr(row, dim) and not row.get(dim):
                        row.set(dim, val)
            for dim, val in hdr_vals.items():
                if val and hasattr(row, dim) and not row.get(dim):
                    row.set(dim, val)

