import frappe
from frappe.model.document import Document
from veritymine.utils.security import validate_mine_hierarchy


class MineDiary(Document):
    def validate(self):
        validate_mine_hierarchy(
            company=self.company,
            mine=self.mine,
            project=self.project,
            working_area=self.working_area,
        )


@frappe.whitelist()
def get_calendar_events(start, end, filters=None):
    """Unified Mine Calendar events combining Mine Diary, Equipment Hire Returns, and Compliance Deadlines."""
    events = []
    diary_rows = frappe.get_all(
        "Mine Diary",
        filters={"record_date": ["between", [start, end]]},
        fields=["name", "title", "record_date", "due_date", "status", "entry_category", "mine"],
    )
    for d in diary_rows:
        events.append(
            {
                "name": d.name,
                "doctype": "Mine Diary",
                "title": f"[{d.entry_category}] {d.title}",
                "start": str(d.record_date),
                "end": str(d.due_date or d.record_date),
                "status": d.status,
            }
        )

    hires = frappe.get_all(
        "Equipment Hire Agreement",
        filters={"docstatus": 1, "expected_return_date": ["between", [start, end]]},
        fields=["name", "customer", "expected_return_date", "status"],
    )
    for h in hires:
        events.append(
            {
                "name": h.name,
                "doctype": "Equipment Hire Agreement",
                "title": f"Hire Return: {h.customer} ({h.name})",
                "start": str(h.expected_return_date),
                "end": str(h.expected_return_date),
                "status": h.status,
            }
        )
    return events

