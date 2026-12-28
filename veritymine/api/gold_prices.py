"""Provider-based automated Gold Market Price integration for VerityMine."""

from datetime import datetime, timezone
import time

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, now_datetime, time_diff_in_seconds
import requests
from veritymine.utils.security import require_roles
from veritymine.veritymine.doctype.gold_market_price.gold_market_price import GRAMS_PER_TROY_OZ

DEFAULT_GOLD_API_URL = "https://api.gold-api.com/price/XAU"


class BaseGoldPriceProvider:
    """Base interface for pluggable gold market price providers."""

    price_source = ""
    pricing_category = "Spot"

    def fetch(self):
        raise NotImplementedError


class GoldAPIProvider(BaseGoldPriceProvider):
    """Free public International Gold Spot provider via api.gold-api.com/price/XAU."""

    price_source = "International Spot"
    pricing_category = "Spot"

    def __init__(self, url=None, timeout=10, retries=2):
        self.url = url or DEFAULT_GOLD_API_URL
        self.timeout = timeout
        self.retries = retries

    def fetch(self):
        last_err = None
        for attempt in range(self.retries + 1):
            try:
                resp = requests.get(self.url, timeout=self.timeout)
                resp.raise_for_status()
                payload = resp.json()
                return self.parse_response(payload)
            except Exception as exc:
                last_err = exc
                if attempt < self.retries:
                    time.sleep(0.5 * (attempt + 1))
        raise RuntimeError(f"GoldAPIProvider failed after {self.retries + 1} attempts: {last_err}")

    def parse_response(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Invalid Gold API response: expected JSON object.")
        if payload.get("symbol") != "XAU":
            raise ValueError(f"Unexpected Gold API symbol: {payload.get('symbol')}")
        price_oz = flt(payload.get("price"))
        if price_oz <= 0:
            raise ValueError(f"Invalid Gold API price: {payload.get('price')}")
        currency = payload.get("currency") or "USD"
        updated_raw = payload.get("updatedAt")
        pub_dt = _parse_iso_to_naive(updated_raw) if updated_raw else now_datetime()
        return {
            "price_source": self.price_source,
            "pricing_category": self.pricing_category,
            "currency": currency,
            "price_per_troy_oz": price_oz,
            "price_per_gram": price_oz / GRAMS_PER_TROY_OZ,
            "provider_updated_at": pub_dt,
            "source_reference": self.url,
        }


PROVIDER_REGISTRY = {
    "International Spot": GoldAPIProvider,
}


def _parse_iso_to_naive(raw_ts):
    if not raw_ts:
        return now_datetime()
    s = str(raw_ts).replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def sync_gold_market_prices(force=False, provider=None):
    """Retrieve and store International Gold Spot price with duplicate prevention & fallback."""
    settings = frappe.get_cached_doc("VerityMine Settings")
    if not force and not int(settings.get("enable_auto_gold_price") or 0):
        return {"status": "disabled"}

    refresh_mins = max(1, int(settings.get("gold_price_refresh_minutes") or 5))
    if not force:
        last_ret = frappe.db.get_value(
            "Gold Market Price",
            {"price_source": "International Spot", "entry_mode": "Automated", "approval_status": "Approved"},
            "retrieved_at",
            order_by="retrieved_at desc",
        )
        if last_ret:
            elapsed = time_diff_in_seconds(now_datetime(), get_datetime(last_ret))
            if elapsed < refresh_mins * 60:
                return {"status": "skipped_interval", "seconds_until_next": int(refresh_mins * 60 - elapsed)}

    prov = provider or GoldAPIProvider(url=settings.get("gold_spot_provider_url") or DEFAULT_GOLD_API_URL)
    try:
        data = prov.fetch()
    except Exception as exc:
        frappe.log_error(frappe.get_traceback(), "VerityMine Automated Gold Price Fetch Failed")
        # Retain last valid price; mark stale if older than 24h
        return {"status": "error", "error": str(exc), "retained_last_valid": True}

    now_dt = now_datetime()
    pub_dt = data["provider_updated_at"]

    # Prevent duplicate historical records for identical provider publication timestamp & price
    existing = frappe.db.get_value(
        "Gold Market Price",
        {
            "price_source": data["price_source"],
            "provider_updated_at": pub_dt,
            "price_per_troy_oz": data["price_per_troy_oz"],
            "approval_status": "Approved",
        },
        "name",
    )
    if existing:
        frappe.db.set_value(
            "Gold Market Price",
            existing,
            {"retrieved_at": now_dt, "is_stale": 0},
            update_modified=False,
        )
        return {"status": "unchanged", "name": existing, "price_per_troy_oz": data["price_per_troy_oz"]}

    doc = frappe.new_doc("Gold Market Price")
    doc.price_source = data["price_source"]
    doc.pricing_category = data["pricing_category"]
    doc.entry_mode = "Automated"
    doc.price_date = pub_dt
    doc.provider_updated_at = pub_dt
    doc.retrieved_at = now_dt
    doc.currency = data["currency"]
    doc.price_per_troy_oz = data["price_per_troy_oz"]
    doc.price_per_gram = data["price_per_gram"]
    doc.approval_status = "Approved"
    doc.is_stale = 0
    doc.source_reference = data["source_reference"]
    doc.insert(ignore_permissions=True)
    return {
        "status": "created",
        "name": doc.name,
        "price_per_troy_oz": doc.price_per_troy_oz,
        "price_per_gram": doc.price_per_gram,
    }


def scheduled_sync_gold_prices():
    """Cron entrypoint (every 5 minutes) to sync gold market prices."""
    sync_gold_market_prices(force=False)


@frappe.whitelist()
def refresh_gold_prices_now():
    """Authorised manual trigger from VerityMine Dashboard to fetch live gold prices immediately."""
    require_roles(
        ["Mining Administrator", "Mine Manager", "Mining Accountant", "Mining Sales Officer"],
        _("refreshing gold market prices"),
    )
    return sync_gold_market_prices(force=True)
