frappe.ui.form.on("Mineral Dispatch", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            project: "project",
            stockpile: "source_stockpile",
        });
    },
});

