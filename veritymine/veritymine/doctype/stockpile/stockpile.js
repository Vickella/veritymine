frappe.ui.form.on("Stockpile", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine" });
        if (frm.doc.company) {
            frm.set_query("warehouse", () => ({
                filters: { company: frm.doc.company, is_group: 0 },
            }));
        }
    },
});
