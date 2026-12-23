frappe.ui.form.on("Mine Working Area", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            mining_claim: "mining_claim",
            project: "project",
        });
        if (frm.doc.mine) {
            frm.set_query("parent_working_area", () => ({
                filters: { mine: frm.doc.mine, is_group: 1 },
            }));
        }
    },
});

