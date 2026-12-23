frappe.ui.form.on("Mineral Assay", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            working_area: "working_area",
        });
    },
});

