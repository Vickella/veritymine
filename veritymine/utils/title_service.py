"""Generate human-readable descriptive titles for VerityMine transactional DocTypes."""


def _fmt_date(val):
    return str(val)[:10] if val else ""


def set_human_readable_title(doc, method=None):
    """Populate `title` field on VerityMine records for Link & List readability."""
    if not doc.meta.has_field("title"):
        return
    dt = doc.doctype
    title = None
    if dt == "Mine Production Log":
        title = f"{doc.get('working_area') or doc.get('mine') or 'Production'} — {doc.get('accepted_quantity') or doc.get('wet_quantity') or 0} {doc.get('uom') or ''} ({_fmt_date(doc.get('production_date'))})"
    elif dt == "Mineral Processing Log":
        title = f"{doc.get('processing_plant') or doc.get('mine') or 'Processing'} — {doc.get('processing_stage') or ''} ({_fmt_date(doc.get('processing_date'))})"
    elif dt == "Mineral Assay":
        title = f"{doc.get('sample_id') or doc.name} — {doc.get('mineral') or ''} ({doc.get('purity_pct') or doc.get('grade_value') or 0}%)"
    elif dt == "Mineral Dispatch":
        title = f"{doc.get('customer') or 'Dispatch'} — {doc.get('dispatch_quantity') or 0} {doc.get('uom') or ''} ({_fmt_date(doc.get('dispatch_date'))})"
    elif dt == "Mineral Custody Receipt":
        title = f"{doc.get('principal_customer') or 'Custody'} — {doc.get('received_quantity') or 0} {doc.get('uom') or ''} ({_fmt_date(doc.get('receipt_date'))})"
    elif dt == "Mineral Settlement":
        title = f"{doc.get('miner_customer') or 'Settlement'} — {doc.get('gross_settlement_value') or 0} ({_fmt_date(doc.get('settlement_date'))})"
    elif dt == "Equipment Hire Agreement":
        title = f"{doc.get('customer') or 'Hire'} — {doc.get('mine') or doc.get('branch') or ''} ({_fmt_date(doc.get('commencement_date'))})"
    elif dt == "Equipment Hire Log":
        title = f"{doc.get('equipment') or 'Equipment'} — {doc.get('billable_quantity') or 0} ({_fmt_date(doc.get('usage_date'))})"
    elif dt == "Equipment Operation Log":
        title = f"{doc.get('equipment') or 'Equipment'} — {doc.get('operating_units') or 0} ({_fmt_date(doc.get('operation_date'))})"
    elif dt == "Gold Market Price":
        title = f"{doc.get('price_source') or 'Spot'}: {doc.get('currency') or 'USD'} {doc.get('price_per_gram') or 0}/g ({_fmt_date(doc.get('price_date'))})"
    elif dt == "Mineral Movement":
        title = f"{doc.get('mine') or 'Movement'} — {doc.get('quantity') or 0} ({_fmt_date(doc.get('movement_date'))})"
    elif dt == "Mineral Reconciliation":
        title = f"{doc.get('mine') or 'Reconciliation'} — {doc.get('mineral') or ''} ({_fmt_date(doc.get('reconciliation_date'))})"
    elif dt == "Mining Accounting Entry":
        title = f"{doc.get('entry_type') or 'Accounting'} — {doc.get('mine') or doc.get('company') or ''} ({_fmt_date(doc.get('posting_date'))})"
    elif dt == "Mining Compliance Record":
        title = f"{doc.get('compliance_title') or 'Compliance'} — {doc.get('mine') or ''}".strip(" —")
    elif dt == "Mining Incident":
        title = f"{doc.get('incident_title') or 'Incident'} — {doc.get('mine') or ''} ({_fmt_date(doc.get('incident_date'))})"
    elif dt == "Weighbridge Ticket":
        title = f"{doc.get('vehicle_number') or 'Ticket'} — {doc.get('net_weight') or 0} ({_fmt_date(doc.get('ticket_date'))})"

    if title:
        doc.title = title[:140]
