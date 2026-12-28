import frappe
from frappe import _
from frappe.utils import flt


def calculate_weighted_average_grade(entries):
    """Calculate mass-weighted average grade.

    entries: iterable of dicts/tuples with (dry_mass, grade)
    Never uses unweighted arithmetic average.
    """
    total_mass = 0.0
    total_contained = 0.0
    for item in entries:
        if isinstance(item, dict):
            mass = flt(item.get("mass") or item.get("dry_quantity") or item.get("quantity"))
            grade = flt(item.get("grade"))
        else:
            mass, grade = flt(item[0]), flt(item[1])
        if mass > 0:
            total_mass += mass
            total_contained += mass * grade
    if total_mass <= 0:
        return 0.0
    return total_contained / total_mass


def get_or_create_mineral_batch(item_code, batch_id=None, mine=None, mineral=None, grade=None, moisture=None):
    """Ensure a native ERPNext Batch exists for traceability."""
    if not item_code:
        frappe.throw(_("Item Code is required to create or resolve a Batch."))
    has_batch = frappe.db.get_value("Item", item_code, "has_batch_no")
    if not has_batch:
        return None
    if batch_id and frappe.db.exists("Batch", batch_id):
        return batch_id

    batch = frappe.new_doc("Batch")
    if batch_id:
        batch.batch_id = batch_id
    batch.item = item_code
    if mine and frappe.db.has_column("Batch", "custom_mine"):
        batch.custom_mine = mine
    if mineral and frappe.db.has_column("Batch", "custom_mineral"):
        batch.custom_mineral = mineral
    if grade is not None and frappe.db.has_column("Batch", "custom_grade"):
        batch.custom_grade = flt(grade)
    if moisture is not None and frappe.db.has_column("Batch", "custom_moisture_pct"):
        batch.custom_moisture_pct = flt(moisture)
    batch.insert(ignore_permissions=True)
    return batch.name


def create_mining_stock_entry(
    company,
    purpose,
    posting_date,
    items,
    mine=None,
    branch=None,
    business_unit=None,
    resource=None,
    project=None,
    cost_center=None,
    remarks=None,
    source_doctype=None,
    source_name=None,
    additional_costs=None,
    submit=True,
):
    """Create a native ERPNext Stock Entry with mining dimensions and traceability."""
    from veritymine.utils.dimensions import apply_dimensions_to_target
    if not items:
        frappe.throw(_("At least one stock item row is required."))

    se = frappe.new_doc("Stock Entry")
    se.company = company
    se.stock_entry_type = purpose
    se.purpose = purpose
    se.posting_date = posting_date
    se.set_posting_time = 1
    if project:
        se.project = project
    if remarks:
        se.remarks = remarks
    if mine and frappe.db.has_column("Stock Entry", "custom_mine"):
        se.custom_mine = mine
    if source_doctype and frappe.db.has_column("Stock Entry", "custom_source_doctype"):
        se.custom_source_doctype = source_doctype
    if source_name and frappe.db.has_column("Stock Entry", "custom_source_document"):
        se.custom_source_document = source_name

    for row in items:
        item_row = se.append("items", {})
        item_row.item_code = row["item_code"]
        item_row.qty = flt(row["qty"])
        if row.get("uom"):
            item_row.uom = row["uom"]
        if row.get("s_warehouse"):
            item_row.s_warehouse = row["s_warehouse"]
        if row.get("t_warehouse"):
            item_row.t_warehouse = row["t_warehouse"]
        if row.get("batch_no"):
            item_row.batch_no = row["batch_no"]
            item_row.use_serial_batch_fields = 1
        if row.get("basic_rate") is not None:
            item_row.basic_rate = flt(row["basic_rate"])
        if row.get("is_finished_item"):
            item_row.is_finished_item = 1
        if row.get("allow_zero_valuation_rate"):
            item_row.allow_zero_valuation_rate = 1
        item_row.cost_center = row.get("cost_center") or cost_center
        if project:
            item_row.project = project

    if additional_costs:
        for cost in additional_costs:
            if flt(cost.get("amount")) > 0 and cost.get("expense_account"):
                se.append(
                    "additional_costs",
                    {
                        "expense_account": cost["expense_account"],
                        "description": cost.get("description") or _("Mining Processing Cost"),
                        "amount": flt(cost["amount"]),
                    },
                )

    apply_dimensions_to_target(
        se,
        overrides={
            "mine": mine,
            "branch": branch,
            "business_unit": business_unit,
            "resource": resource,
        },
    )

    se.insert()
    if submit:
        se.submit()
    return se

