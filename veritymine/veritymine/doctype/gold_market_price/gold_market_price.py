import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

GRAMS_PER_TROY_OZ = 31.1034768


class GoldMarketPrice(Document):
    def validate(self):
        if flt(self.price_per_troy_oz) < 0 or flt(self.price_per_gram) < 0:
            frappe.throw(_("Gold market price cannot be negative."))
        if flt(self.price_per_troy_oz) > 0 and flt(self.price_per_gram) == 0:
            self.price_per_gram = flt(self.price_per_troy_oz) / GRAMS_PER_TROY_OZ
        elif flt(self.price_per_gram) > 0 and flt(self.price_per_troy_oz) == 0:
            self.price_per_troy_oz = flt(self.price_per_gram) * GRAMS_PER_TROY_OZ


@frappe.whitelist()
def get_latest_gold_prices():
    """Return latest approved Gold Market Price per source for dashboard display."""
    rows = frappe.db.sql(
        """
        SELECT g1.price_source, g1.price_date, g1.currency, g1.price_per_troy_oz, g1.price_per_gram, g1.is_stale, g1.source_reference
        FROM `tabGold Market Price` g1
        INNER JOIN (
            SELECT price_source, MAX(price_date) AS max_dt
            FROM `tabGold Market Price`
            WHERE approval_status = 'Approved'
            GROUP BY price_source
        ) g2 ON g1.price_source = g2.price_source AND g1.price_date = g2.max_dt
        WHERE g1.approval_status = 'Approved'
        ORDER BY g1.price_source ASC
        """,
        as_dict=True,
    )
    return rows
