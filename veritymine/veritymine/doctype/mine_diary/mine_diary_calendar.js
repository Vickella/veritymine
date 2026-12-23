frappe.views.calendar["Mine Diary"] = {
    field_map: {
        start: "record_date",
        end: "due_date",
        id: "name",
        title: "title",
        status: "status",
        allDay: "allDay",
    },
    get_events_method: "veritymine.veritymine.doctype.mine_diary.mine_diary.get_calendar_events",
};

