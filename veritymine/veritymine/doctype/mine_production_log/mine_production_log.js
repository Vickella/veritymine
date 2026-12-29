frappe.ui.form.on("Mine Production Log", {
    resource(frm) {
        if (!frm.doc.resource) return;
        frappe.db.get_value(
            "Mining Resource",
            frm.doc.resource,
            ["company", "owning_branch", "business_unit", "mine", "linked_working_area", "primary_mineral"],
            (r) => {
                if (!r) return;
                if (r.company && !frm.doc.company) frm.set_value("company", r.company);
                if (r.owning_branch && !frm.doc.branch) frm.set_value("branch", r.owning_branch);
                if (r.business_unit && !frm.doc.business_unit) frm.set_value("business_unit", r.business_unit);
                if (r.mine && !frm.doc.mine) frm.set_value("mine", r.mine);
                if (r.linked_working_area && !frm.doc.working_area) frm.set_value("working_area", r.linked_working_area);
                if (r.primary_mineral && !frm.doc.mineral) frm.set_value("mineral", r.primary_mineral);
            }
        );
    },

    working_area(frm) {
        if (!frm.doc.working_area) return;
        frappe.db.get_value(
            "Mine Working Area",
            frm.doc.working_area,
            ["company", "branch", "business_unit", "mine", "resource", "primary_mineral"],
            (r) => {
                if (!r) return;
                if (r.company && !frm.doc.company) frm.set_value("company", r.company);
                if (r.branch && !frm.doc.branch) frm.set_value("branch", r.branch);
                if (r.business_unit && !frm.doc.business_unit) frm.set_value("business_unit", r.business_unit);
                if (r.mine && !frm.doc.mine) frm.set_value("mine", r.mine);
                if (r.resource && !frm.doc.resource) frm.set_value("resource", r.resource);
                if (r.primary_mineral && !frm.doc.mineral) frm.set_value("mineral", r.primary_mineral);
            }
        );
    },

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
            frm.add_custom_button(__("Transfer to Stockpile / Movement"), () => {
                frappe.new_doc("Mineral Movement", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.branch,
                    mineral: frm.doc.mineral,
                    movement_date: frm.doc.production_date,
                    quantity: frm.doc.accepted_quantity || frm.doc.wet_quantity,
                    uom: frm.doc.uom,
                    source_working_area: frm.doc.working_area,
                    destination_stockpile: frm.doc.destination_stockpile,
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

