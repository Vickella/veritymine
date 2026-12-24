frappe.ui.form.on("Mineral Dispatch", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            project: "project",
            stockpile: "source_stockpile",
        });
        if (frm.doc.docstatus === 1 && frm.doc.dispatch_type === "Sale of Own Minerals" && !frm.doc.sales_invoice) {
            frm.add_custom_button(__("Create Sales Invoice"), () => {
                frappe.call({
                    method: "veritymine.veritymine.doctype.mineral_dispatch.mineral_dispatch.create_own_mineral_sales_invoice",
                    args: { dispatch_name: frm.doc.name, submit: 0 },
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

