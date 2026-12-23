frappe.ui.form.on("Mine Production Log", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            project: "project",
            working_area: "working_area",
            stockpile: "destination_stockpile",
        });
    },
});

