frappe.ui.form.on("Mineral", {
    refresh(frm) {
        if (!frm.is_new()) {
            frm.add_custom_button(__("Activate Standard Mineral Items"), () => {
                frappe.call({
                    method: "veritymine.veritymine.doctype.mineral.mineral.activate_mineral_items",
                    args: { mineral_name: frm.doc.name },
                    freeze: true,
                    callback(r) {
                        if (!r.exc) {
                            frappe.show_alert({
                                message: __("Mineral items activated."),
                                indicator: "green",
                            });
                            frm.reload_doc();
                        }
                    },
                });
            }, __("Actions"));
        }
    },
});

