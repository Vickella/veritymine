frappe.ui.form.on("Mineral Movement", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            project: "project",
            stockpile: "source_stockpile",
        });
        if (frm.doc.company || frm.doc.mine) {
            frm.set_query("destination_stockpile", () => {
                const filters = {};
                if (frm.doc.company) filters.company = frm.doc.company;
                if (frm.doc.mine) filters.mine = frm.doc.mine;
                return { filters };
            });
        }
    },
});

