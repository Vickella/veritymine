frappe.ui.form.on("Equipment Hire Agreement", {
    setup(frm) {
        frm.set_query("resource", "equipment_lines", () => ({
            filters: {
                company: frm.doc.company || undefined,
                hire_eligible: 1,
                availability_status: ["!=", "Unavailable"],
            },
        }));
        frm.set_query("equipment", "equipment_lines", () => ({
            filters: frm.doc.company ? { company: frm.doc.company } : {},
        }));
    },

    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine", project: "project" });
        if (frm.doc.docstatus === 1) {
            frappe.call({
                method: "veritymine.veritymine.doctype.equipment_hire_agreement.equipment_hire_agreement.get_booking_financial_summary",
                args: { agreement_name: frm.doc.name },
                callback(r) {
                    if (!r.message) return;
                    const s = r.message;
                    frm.dashboard.set_headline_alert(
                        __("Charged: {0} | Paid: {1} | Outstanding: {2}", [
                            format_currency(s.amount_charged, frm.doc.currency),
                            format_currency(s.amount_paid, frm.doc.currency),
                            format_currency(s.outstanding_amount, frm.doc.currency),
                        ]),
                        s.outstanding_amount > 0 ? "orange" : "green"
                    );
                },
            });

            if (!["Returned", "Settled", "Closed", "Cancelled"].includes(frm.doc.status)) {
                frm.add_custom_button(__("Record Usage & Invoice"), () => {
                    const eqs = (frm.doc.equipment_lines || []).map((r) => r.equipment).filter(Boolean);
                    frappe.prompt([
                        { fieldname: "equipment", label: __("Equipment"), fieldtype: "Select", options: eqs.join("\n"), default: eqs[0], reqd: 1 },
                        { fieldname: "billable_quantity", label: __("Billable Quantity"), fieldtype: "Float", default: 1, reqd: 1 },
                        { fieldname: "create_invoice", label: __("Generate Draft Sales Invoice"), fieldtype: "Check", default: 1 },
                    ], (vals) => {
                        frappe.call({
                            method: "veritymine.veritymine.doctype.equipment_hire_agreement.equipment_hire_agreement.record_usage_and_invoice",
                            args: {
                                agreement_name: frm.doc.name,
                                equipment: vals.equipment,
                                billable_quantity: vals.billable_quantity,
                                create_invoice: vals.create_invoice,
                            },
                            callback(res) {
                                if (!res.exc && res.message) {
                                    frappe.show_alert({ message: __("Recorded Hire Log {0}", [res.message.hire_log]), indicator: "green" });
                                    if (res.message.sales_invoice) {
                                        frappe.set_route("Form", "Sales Invoice", res.message.sales_invoice);
                                    } else {
                                        frm.reload_doc();
                                    }
                                }
                            },
                        });
                    }, __("Record Usage"), __("Submit Usage"));
                }, __("Actions"));

                frm.add_custom_button(__("Extend Booking"), () => {
                    frappe.prompt([
                        { fieldname: "new_return_date", label: __("New Expected Return Date"), fieldtype: "Date", default: frm.doc.expected_return_date, reqd: 1 },
                    ], (vals) => {
                        frappe.call({
                            method: "veritymine.veritymine.doctype.equipment_hire_agreement.equipment_hire_agreement.extend_booking",
                            args: { agreement_name: frm.doc.name, new_return_date: vals.new_return_date },
                            callback(res) { if (!res.exc) frm.reload_doc(); },
                        });
                    }, __("Extend Booking"), __("Update"));
                }, __("Actions"));

                frm.add_custom_button(__("Record Payment"), () => {
                    frappe.new_doc("Payment Entry", {
                        payment_type: "Receive",
                        company: frm.doc.company,
                        party_type: "Customer",
                        party: frm.doc.customer,
                    });
                }, __("Create"));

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
        }
    },
});

frappe.ui.form.on("Equipment Hire Line", {
    resource(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (!row.resource) return;
        frappe.call({
            method: "veritymine.veritymine.doctype.mining_resource.mining_resource.get_resource_booking_defaults",
            args: { resource: row.resource, customer: frm.doc.customer },
            callback(r) {
                if (!r.message) return;
                const d = r.message;
                if (d.equipment) frappe.model.set_value(cdt, cdn, "equipment", d.equipment);
                if (d.service_item) frappe.model.set_value(cdt, cdn, "service_item", d.service_item);
                if (d.billing_basis) frappe.model.set_value(cdt, cdn, "billing_basis", d.billing_basis);
                if (d.rate) frappe.model.set_value(cdt, cdn, "rate", d.rate);
            },
        });
    },
});
