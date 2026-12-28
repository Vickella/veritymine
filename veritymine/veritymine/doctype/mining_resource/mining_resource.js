frappe.ui.form.on("Mining Resource", {
    refresh(frm) {
        if (frm.is_new()) return;

        const rtype = frm.doc.resource_type;
        const extraction_types = ["Shaft", "Mining Pit", "Mining Block"];
        const processing_types = ["Tank", "Boiler", "Crusher", "Roundmill", "Ball Mill", "Processing Facility"];

        if (extraction_types.includes(rtype)) {
            frm.add_custom_button(__("Record Production"), () => {
                frappe.new_doc("Mine Production Log", {
                    company: frm.doc.company,
                    branch: frm.doc.owning_branch,
                    business_unit: frm.doc.business_unit,
                    mine: frm.doc.mine,
                    resource: frm.doc.name,
                    working_area: frm.doc.source_doctype === "Mine Working Area" ? frm.doc.source_document : "",
                });
            }, __("Create"));
        }

        if (processing_types.includes(rtype)) {
            frm.add_custom_button(__("Record Processing"), () => {
                frappe.new_doc("Mineral Processing Log", {
                    company: frm.doc.company,
                    branch: frm.doc.owning_branch,
                    business_unit: frm.doc.business_unit,
                    mine: frm.doc.mine,
                    resource: frm.doc.name,
                    processing_plant: frm.doc.source_doctype === "Processing Plant" ? frm.doc.source_document : "",
                });
            }, __("Create"));
        }

        if (!extraction_types.includes(rtype)) {
            frm.add_custom_button(__("Record Equipment Usage"), () => {
                frappe.new_doc("Equipment Operation Log", {
                    company: frm.doc.company,
                    equipment: frm.doc.source_doctype === "Equipment Register" ? frm.doc.source_document : "",
                });
            }, __("Create"));
            frm.add_custom_button(__("Create Hire Agreement"), () => {
                frappe.new_doc("Equipment Hire Agreement", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                });
            }, __("Create"));
        }

        frm.add_custom_button(__("Issue Chemicals / Fuel"), () => {
            frappe.new_doc("Stock Entry", {
                stock_entry_type: "Material Issue",
                company: frm.doc.company,
                branch: frm.doc.owning_branch,
                business_unit: frm.doc.business_unit,
                mine: frm.doc.mine,
                resource: frm.doc.name,
            });
        }, __("Create"));

        frm.add_custom_button(__("Resource Performance"), () => {
            frappe.set_route("query-report", "Resource Profitability and Utilisation", {
                company: frm.doc.company,
                owning_branch: frm.doc.owning_branch || "",
            });
        }, __("View"));

        frm.add_custom_button(__("GL Transactions"), () => {
            frappe.set_route("query-report", "General Ledger", {
                company: frm.doc.company,
                resource: frm.doc.name,
            });
        }, __("View"));
    },
});
