import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate


def check_compliance_deadlines():
    """Daily check for Mining Claims and Mining Compliance Records nearing expiry or renewal."""
    if not frappe.db.table_exists("tabMining Compliance Record"):
        return
    today = getdate(nowdate())
    warning_date = add_days(today, 30)

    expiring_claims = frappe.get_all(
        "Mining Claim",
        filters={
            "expiry_date": ["between", [today, warning_date]],
            "compliance_status": ["not in", ["Expired", "Relinquished", "Cancelled"]],
        },
        fields=["name", "claim_name", "company", "expiry_date"],
    )
    for claim in expiring_claims:
        _create_system_notification_log(
            subject=_("Mining Claim Renewal Due: {0}").format(claim.claim_name or claim.name),
            document_type="Mining Claim",
            document_name=claim.name,
            message=_("Mining Claim {0} expires on {1}.").format(claim.name, claim.expiry_date),
        )


def check_overdue_equipment_hires():
    """Daily check to flag active Equipment Hire Agreements past expected return date."""
    if not frappe.db.table_exists("tabEquipment Hire Agreement"):
        return
    today = getdate(nowdate())
    overdue = frappe.get_all(
        "Equipment Hire Agreement",
        filters={
            "docstatus": 1,
            "status": ["in", ["Active", "Partially Billed"]],
            "expected_return_date": ["<", today],
        },
        pluck="name",
    )
    for name in overdue:
        frappe.db.set_value("Equipment Hire Agreement", name, "status", "Overdue")


def send_mine_diary_reminders():
    """Daily check for Mine Diary entries with reminder_date == today."""
    if not frappe.db.table_exists("tabMine Diary"):
        return
    today = getdate(nowdate())
    entries = frappe.get_all(
        "Mine Diary",
        filters={"reminder_date": today, "status": ["not in", ["Completed", "Closed", "Cancelled"]]},
        fields=["name", "title", "responsible_user", "due_date"],
    )
    for entry in entries:
        if entry.responsible_user:
            _create_system_notification_log(
                subject=_("Mine Diary Reminder: {0}").format(entry.title or entry.name),
                document_type="Mine Diary",
                document_name=entry.name,
                message=_("Follow-up due on {0}.").format(entry.due_date or today),
                for_user=entry.responsible_user,
            )


def mark_stale_gold_prices():
    """Flag approved Gold Market Prices older than 24 hours as stale."""
    if not frappe.db.table_exists("tabGold Market Price"):
        return
    cutoff = add_days(nowdate(), -1)
    frappe.db.sql(
        """
        UPDATE `tabGold Market Price`
        SET is_stale = 1
        WHERE approval_status = 'Approved'
          AND DATE(price_date) < %s
          AND is_stale = 0
        """,
        (cutoff,),
    )


def _create_system_notification_log(subject, document_type, document_name, message, for_user=None):
    user = for_user or "Administrator"
    if not frappe.db.exists("User", user):
        return
    exists = frappe.db.exists(
        "Notification Log",
        {
            "document_type": document_type,
            "document_name": document_name,
            "subject": subject,
            "for_user": user,
            "creation": [">=", nowdate()],
        },
    )
    if exists:
        return
    log = frappe.new_doc("Notification Log")
    log.subject = subject
    log.email_content = message
    log.document_type = document_type
    log.document_name = document_name
    log.for_user = user
    log.type = "Alert"
    log.insert(ignore_permissions=True)

