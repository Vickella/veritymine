frappe.ui.form.on("Equipment Hire Agreement", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine", project: "project" });
        if (frm.doc.docstatus === 1 && !["Returned", "Settled", "Closed", "Cancelled"].includes(frm.doc.status)) {
            frm.add_custom_button(__("Mark Equipment Returned"), () => {
                frappe.call({
                    method: "veritymine.veritymine.doctype.equipment_hire_agreement.equipment_hire_agreement.mark_equipment_returned",
                    args: { agreement_name: frm.doc.name },
                    callback(r) {
                        if (!r.exc) frm.reload_doc();
                    },
                });
            }, __("Actions"));
        }
    },
});

