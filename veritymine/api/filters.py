import frappe


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_mining_projects(doctype, txt, searchfield, start, page_len, filters):
    """Filter native ERPNext Projects marked as mining projects, scoped by company and mine."""
    conditions = ["p.is_active = 'Yes'"]
    values = {"txt": f"%{txt}%", "start": start, "page_len": page_len}

    if frappe.db.has_column("Project", "custom_is_mining_project"):
        conditions.append("p.custom_is_mining_project = 1")

    if filters:
        if filters.get("company"):
            conditions.append("p.company = %(company)s")
            values["company"] = filters["company"]
        if filters.get("mine") and frappe.db.has_column("Project", "custom_mine"):
            conditions.append("(p.custom_mine = %(mine)s OR IFNULL(p.custom_mine, '') = '')")
            values["mine"] = filters["mine"]

    where_clause = " AND ".join(conditions)
    return frappe.db.sql(
        f"""
        SELECT p.name, p.project_name
        FROM `tabProject` p
        WHERE {where_clause}
          AND (p.name LIKE %(txt)s OR p.project_name LIKE %(txt)s)
        ORDER BY p.modified DESC
        LIMIT %(start)s, %(page_len)s
        """,
        values,
    )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_mineral_items(doctype, txt, searchfield, start, page_len, filters):
    """Filter Items linked to a specific Mineral or mining item group."""
    conditions = ["i.disabled = 0"]
    values = {"txt": f"%{txt}%", "start": start, "page_len": page_len}

    if filters and filters.get("mineral") and frappe.db.has_column("Item", "custom_mineral"):
        conditions.append("i.custom_mineral = %(mineral)s")
        values["mineral"] = filters["mineral"]

    where_clause = " AND ".join(conditions)
    return frappe.db.sql(
        f"""
        SELECT i.name, i.item_name
        FROM `tabItem` i
        WHERE {where_clause}
          AND (i.name LIKE %(txt)s OR i.item_name LIKE %(txt)s)
        ORDER BY i.item_name ASC
        LIMIT %(start)s, %(page_len)s
        """,
        values,
    )

