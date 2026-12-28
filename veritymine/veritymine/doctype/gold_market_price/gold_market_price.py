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
    """Return latest approved Gold Market Price per source/category with price change & delta %."""
    rows = frappe.db.sql(
        """
        SELECT g1.name, g1.price_source, IFNULL(g1.pricing_category, 'Spot') AS pricing_category,
               IFNULL(g1.entry_mode, 'Manual') AS entry_mode,
               g1.price_date, g1.provider_updated_at, g1.retrieved_at,
               g1.currency, g1.price_per_troy_oz, g1.price_per_gram,
               g1.is_stale, g1.source_reference
        FROM `tabGold Market Price` g1
        INNER JOIN (
            SELECT price_source, IFNULL(pricing_category, 'Spot') AS pcat, MAX(price_date) AS max_dt
            FROM `tabGold Market Price`
            WHERE approval_status = 'Approved'
            GROUP BY price_source, IFNULL(pricing_category, 'Spot')
        ) g2 ON g1.price_source = g2.price_source
            AND IFNULL(g1.pricing_category, 'Spot') = g2.pcat
            AND g1.price_date = g2.max_dt
        WHERE g1.approval_status = 'Approved'
        ORDER BY g1.price_source ASC, pricing_category ASC
        """,
        as_dict=True,
    )
    for row in rows:
        prev = frappe.db.sql(
            """
            SELECT price_per_gram, price_per_troy_oz
            FROM `tabGold Market Price`
            WHERE approval_status = 'Approved'
              AND price_source = %s
              AND IFNULL(pricing_category, 'Spot') = %s
              AND name != %s
              AND price_date <= %s
            ORDER BY price_date DESC, creation DESC
            LIMIT 1
            """,
            (row.price_source, row.pricing_category, row.name, row.price_date),
            as_dict=True,
        )
        if prev and flt(prev[0].price_per_gram) > 0:
            prev_g = flt(prev[0].price_per_gram)
            diff_g = flt(row.price_per_gram) - prev_g
            row.previous_price_per_gram = prev_g
            row.price_change = diff_g
            row.price_change_pct = (diff_g / prev_g) * 100.0
        else:
            row.previous_price_per_gram = 0.0
            row.price_change = 0.0
            row.price_change_pct = 0.0
    return rows
