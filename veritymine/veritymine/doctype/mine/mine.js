frappe.ui.form.on("Mine", {
    refresh(frm) {
        if (frm.doc.company) {
            frm.set_query("default_cost_center", () => ({
                filters: { company: frm.doc.company, is_group: 0 },
            }));
            frm.set_query("default_ore_warehouse", () => ({
                filters: { company: frm.doc.company, is_group: 0 },
            }));
            frm.set_query("default_finished_warehouse", () => ({
                filters: { company: frm.doc.company, is_group: 0 },
            }));
        }
    },
});

