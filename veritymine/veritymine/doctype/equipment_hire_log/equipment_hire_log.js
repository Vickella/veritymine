frappe.ui.form.on("Equipment Hire Log", {
    refresh(frm) {
        if (frm.doc.docstatus === 1 && frm.doc.billing_status === "Unbilled" && !frm.doc.sales_invoice) {
            frm.add_custom_button(__("Create Sales Invoice"), () => {
                frappe.call({
                    method: "veritymine.veritymine.doctype.equipment_hire_log.equipment_hire_log.create_hire_sales_invoice",
                    args: { hire_log_names: [frm.doc.name], submit: 0 },
                    freeze: true,
                    callback(r) {
                        if (r.message) {
                            frappe.set_route("Form", "Sales Invoice", r.message);
                        }
                    },
                });
            }, __("Create"));
        }
    },
});

