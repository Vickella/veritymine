frappe.ui.form.on("Mining Claim", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine" });
    },
});
