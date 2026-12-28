frappe.ui.form.on("Mineral Processing Log", {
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

