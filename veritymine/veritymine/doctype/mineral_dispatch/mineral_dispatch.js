frappe.ui.form.on("Mineral Dispatch", {
    source_stockpile(frm) {
        if (!frm.doc.source_stockpile) return;
        frappe.db.get_value("Stockpile", frm.doc.source_stockpile, ["company", "mine", "mineral", "uom"], (r) => {
            if (!r) return;
            if (r.company && !frm.doc.company) frm.set_value("company", r.company);
            if (r.mine && !frm.doc.mine) frm.set_value("mine", r.mine);
            if (r.mineral && !frm.doc.mineral) frm.set_value("mineral", r.mineral);
            if (r.uom && !frm.doc.uom) frm.set_value("uom", r.uom);
        });
    },

    dispatch_quantity(frm) {
        frm.trigger("recalc_expected_value");
    },

    grade_or_purity(frm) {
        frm.trigger("recalc_expected_value");
    },

    agreed_unit_price(frm) {
        frm.trigger("recalc_expected_value");
    },

    recalc_expected_value(frm) {
        if (frm.doc.agreed_unit_price && frm.doc.dispatch_quantity) {
            const purity = flt(frm.doc.grade_or_purity) > 0 ? flt(frm.doc.grade_or_purity) / 100.0 : 1.0;
            const val = flt(frm.doc.dispatch_quantity) * purity * flt(frm.doc.agreed_unit_price);
            frm.set_value("expected_gross_value", flt(val, 2));
        }
    },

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

