frappe.ui.form.on("Mineral Processing Log", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            project: "project",
            processing_plant: "processing_plant",
        });
    },
});

