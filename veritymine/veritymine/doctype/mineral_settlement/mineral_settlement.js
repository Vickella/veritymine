frappe.ui.form.on("Mineral Settlement", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine" });
        if (frm.doc.company) {
            frm.set_query("bank_account", () => ({
                filters: { company: frm.doc.company, account_type: ["in", ["Bank", "Cash"]], is_group: 0 },
            }));
        }
    },
});

