frappe.ui.form.on("Mineral Processing Log", {
    resource(frm) {
        if (!frm.doc.resource) return;
        frappe.db.get_value(
            "Mining Resource",
            frm.doc.resource,
            ["company", "owning_branch", "business_unit", "mine", "linked_processing_plant"],
            (r) => {
                if (!r) return;
                if (r.company && !frm.doc.company) frm.set_value("company", r.company);
                if (r.owning_branch && !frm.doc.branch) frm.set_value("branch", r.owning_branch);
                if (r.business_unit && !frm.doc.business_unit) frm.set_value("business_unit", r.business_unit);
                if (r.mine && !frm.doc.mine) frm.set_value("mine", r.mine);
                if (r.linked_processing_plant && !frm.doc.processing_plant) {
                    frm.set_value("processing_plant", r.linked_processing_plant);
                }
            }
        );
    },

    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            branch: "branch",
            mine: "mine",
            resource: "resource",
            project: "project",
            processing_plant: "processing_plant",
        });
        if (frm.doc.docstatus === 1) {
            frm.add_custom_button(__("Transfer to Boiler / Next Stage"), () => {
                frappe.new_doc("Mineral Processing Log", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.branch,
                    business_unit: frm.doc.business_unit,
                    project: frm.doc.project,
                    ownership_mode: frm.doc.ownership_mode,
                    processing_date: frappe.datetime.get_today(),
                });
            }, __("Create"));
            const out_batch = (frm.doc.outputs || []).find((r) => r.batch_no)?.batch_no;
            frm.add_custom_button(__("Record Assay"), () => {
                frappe.new_doc("Mineral Assay", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    batch_no: out_batch || "",
                    sampling_date: frappe.datetime.get_today(),
                });
            }, __("Create"));
            frm.add_custom_button(__("Dispatch Gold"), () => {
                frappe.new_doc("Mineral Dispatch", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.branch,
                    business_unit: frm.doc.business_unit,
                    batch_no: out_batch || "",
                });
            }, __("Create"));
            if (out_batch) {
                frm.add_custom_button(__("Batch Genealogy"), () => {
                    veritymine.show_batch_genealogy(out_batch);
                }, __("View"));
            }
        }
    },
});

