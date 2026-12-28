"""Batch genealogy and forward/backward traceability across shafts, tanks, boilers, dispatches, and sales."""

import frappe


@frappe.whitelist()
def get_batch_genealogy(batch_no):
    """Trace a batch backward to source shafts/production logs and forward to processing, dispatches, and sales."""
    if not batch_no:
        return {"batch": None, "upstream": [], "downstream": [], "sales": []}

    upstream = frappe.db.sql(
        """
        SELECT DISTINCT
            mpl.name AS processing_log,
            mpl.processing_date,
            mpl.processing_stage,
            mpl.resource,
            pil.batch_no AS input_batch,
            pil.input_qty,
            pil.feed_grade
        FROM `tabProcessing Output Line` pol
        INNER JOIN `tabMineral Processing Log` mpl ON mpl.name = pol.parent
        LEFT JOIN `tabProcessing Input Line` pil ON pil.parent = mpl.name
        WHERE mpl.docstatus = 1 AND pol.batch_no = %s
        ORDER BY mpl.processing_date ASC
        """,
        (batch_no,),
        as_dict=True,
    )

    production = frappe.db.sql(
        """
        SELECT DISTINCT
            pl.name AS production_log,
            pl.production_date,
            pl.mine,
            pl.working_area,
            pl.resource,
            pl.accepted_quantity,
            pl.estimated_grade
        FROM `tabMine Production Log` pl
        INNER JOIN `tabStock Entry` se ON se.name = pl.stock_entry
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE pl.docstatus = 1 AND sed.batch_no = %s
        """,
        (batch_no,),
        as_dict=True,
    )

    downstream = frappe.db.sql(
        """
        SELECT DISTINCT
            mpl.name AS processing_log,
            mpl.processing_date,
            mpl.processing_stage,
            mpl.resource,
            pol.batch_no AS output_batch,
            pol.output_qty
        FROM `tabProcessing Input Line` pil
        INNER JOIN `tabMineral Processing Log` mpl ON mpl.name = pil.parent
        LEFT JOIN `tabProcessing Output Line` pol ON pol.parent = mpl.name
        WHERE mpl.docstatus = 1 AND pil.batch_no = %s
        ORDER BY mpl.processing_date ASC
        """,
        (batch_no,),
        as_dict=True,
    )

    sales = frappe.db.sql(
        """
        SELECT
            md.name AS dispatch,
            md.dispatch_date,
            md.dispatch_type,
            md.buyer_customer,
            md.dispatch_quantity,
            md.expected_gross_value,
            md.sales_invoice
        FROM `tabMineral Dispatch` md
        WHERE md.docstatus = 1 AND md.batch_no = %s
        ORDER BY md.dispatch_date DESC
        """,
        (batch_no,),
        as_dict=True,
    )

    return {
        "batch": batch_no,
        "production": production,
        "upstream": upstream,
        "downstream": downstream,
        "sales": sales,
    }
