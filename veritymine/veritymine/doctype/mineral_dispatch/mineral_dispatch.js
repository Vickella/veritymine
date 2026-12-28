frappe.ui.form.on("Mineral Dispatch", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            branch: "branch",
            mine: "mine",
            resource: "resource",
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
        if (frm.doc.docstatus === 1) {
            frm.add_custom_button(__("Create Mineral Settlement"), () => {
                frappe.new_doc("Mineral Settlement", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.branch,
                    business_unit: frm.doc.business_unit,
                    mineral_dispatch: frm.doc.name,
                    mineral: frm.doc.mineral,
                    final_accepted_quantity: frm.doc.dispatch_quantity,
                    uom: frm.doc.uom,
                    final_grade_or_purity: frm.doc.grade_or_purity,
                    currency: frm.doc.currency,
                    gross_settlement_value: frm.doc.expected_gross_value,
                });
            }, __("Create"));
            if (frm.doc.batch_no) {
                frm.add_custom_button(__("Batch Genealogy"), () => {
                    veritymine.show_batch_genealogy(frm.doc.batch_no);
                }, __("View"));
            }
        }
    },
});

