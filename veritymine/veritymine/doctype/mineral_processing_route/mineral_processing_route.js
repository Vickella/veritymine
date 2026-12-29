frappe.ui.form.on("Mineral Processing Route", {
    refresh(frm) {
        if (frm.doc.docstatus === 0) {
            frm.add_custom_button(__("Apply Standard Template"), () => {
                const templates = {
                    "Standard Gold CIL (Crushing -> Milling -> Tank -> Boiler)": [
                        { stage_order: 1, stage_name: "Crushing & Screening", stage_code: "CRU", input_classification: "Run-of-Mine Ore", output_classification: "Crushed Ore", cost_allocation_policy: "Actual Direct Cost" },
                        { stage_order: 2, stage_name: "Milling / Grinding", stage_code: "MIL", input_classification: "Crushed Ore", output_classification: "Milled Slurry / Pulp", cost_allocation_policy: "Actual Direct Cost" },
                        { stage_order: 3, stage_name: "Tank Leaching / CIL", stage_code: "TNK", input_classification: "Milled Slurry / Pulp", output_classification: "Loaded Carbon / Eluate", cost_allocation_policy: "Actual Direct Cost" },
                        { stage_order: 4, stage_name: "Boiler & Gold Recovery", stage_code: "BLR", input_classification: "Loaded Carbon / Eluate", output_classification: "Finished Mineral Product", cost_allocation_policy: "Actual Direct Cost" },
                    ],
                    "Crushing & Milling Only": [
                        { stage_order: 1, stage_name: "Crushing & Screening", stage_code: "CRU", input_classification: "Run-of-Mine Ore", output_classification: "Crushed Ore", cost_allocation_policy: "Actual Direct Cost" },
                        { stage_order: 2, stage_name: "Milling / Grinding", stage_code: "MIL", input_classification: "Crushed Ore", output_classification: "Concentrate / Intermediate", cost_allocation_policy: "Actual Direct Cost" },
                    ],
                    "Direct Tank-to-Boiler Recovery": [
                        { stage_order: 1, stage_name: "Tank Processing", stage_code: "TNK", input_classification: "Run-of-Mine Ore", output_classification: "Loaded Carbon / Eluate", cost_allocation_policy: "Actual Direct Cost" },
                        { stage_order: 2, stage_name: "Boiler & Gold Recovery", stage_code: "BLR", input_classification: "Loaded Carbon / Eluate", output_classification: "Finished Mineral Product", cost_allocation_policy: "Actual Direct Cost" },
                    ],
                };
                frappe.prompt([
                    { fieldname: "template", label: __("Processing Template"), fieldtype: "Select", options: Object.keys(templates).join("\n"), reqd: 1 },
                ], (vals) => {
                    frm.clear_table("stages");
                    (templates[vals.template] || []).forEach((row) => {
                        const r = frm.add_child("stages");
                        Object.assign(r, row);
                    });
                    frm.refresh_field("stages");
                    frappe.show_alert({ message: __("Template stages populated — customise as needed."), indicator: "green" });
                }, __("Apply Processing Route Template"), __("Populate Stages"));
            }, __("Actions"));
        }
    },
});
