frappe.ui.form.on("Mine Production Log", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            branch: "branch",
            mine: "mine",
            resource: "resource",
            project: "project",
            working_area: "working_area",
            stockpile: "destination_stockpile",
        });
        if (frm.doc.docstatus === 1) {
            frm.add_custom_button(__("Load Tank / Processing Log"), () => {
                frappe.new_doc("Mineral Processing Log", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.branch,
                    project: frm.doc.project,
                    processing_date: frm.doc.production_date,
                });
            }, __("Create"));
            frm.add_custom_button(__("Weighbridge Ticket"), () => {
                frappe.new_doc("Weighbridge Ticket", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    mineral: frm.doc.mineral,
                    working_area: frm.doc.working_area,
                    production_log: frm.doc.name,
                });
            }, __("Create"));
        }
    },
});

