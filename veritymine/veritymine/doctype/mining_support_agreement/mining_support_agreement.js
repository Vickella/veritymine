frappe.ui.form.on("Mining Support Agreement", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine", project: "project" });
        if (frm.doc.docstatus === 1) {
            frappe.call({
                method: "veritymine.veritymine.doctype.mining_support_agreement.mining_support_agreement.get_agreement_balances",
                args: { agreement_name: frm.doc.name },
                callback(r) {
                    if (!r.message) return;
                    const b = r.message;
                    frm.dashboard.set_headline_alert(
                        __("Charges: {0} | Recovered: {1} | Outstanding: {2}", [
                            format_currency(b.total_charges_invoiced || 0, frm.doc.currency),
                            format_currency(b.total_recovered || 0, frm.doc.currency),
                            format_currency(b.outstanding_balance || 0, frm.doc.currency),
                        ]),
                        (b.outstanding_balance || 0) > 0 ? "orange" : "green"
                    );
                },
            });
            frm.add_custom_button(__("Refresh Ledger Balances"), () => {
                frappe.call({
                    method: "veritymine.veritymine.doctype.mining_support_agreement.mining_support_agreement.get_agreement_balances",
                    args: { agreement_name: frm.doc.name },
                    callback(r) {
                        if (!r.exc) frm.reload_doc();
                    },
                });
            }, __("Actions"));
            frm.add_custom_button(__("Book Resource / Hire"), () => {
                frappe.new_doc("Equipment Hire Agreement", {
                    company: frm.doc.company,
                    customer: frm.doc.customer,
                    mine: frm.doc.mine,
                    mining_support_agreement: frm.doc.name,
                    currency: frm.doc.currency,
                });
            }, __("Create"));
            frm.add_custom_button(__("Receive Mineral Custody"), () => {
                frappe.new_doc("Mineral Custody Receipt", {
                    company: frm.doc.company,
                    principal_customer: frm.doc.customer,
                    support_agreement: frm.doc.name,
                    mine: frm.doc.mine,
                    mineral: frm.doc.mineral,
                });
            }, __("Create"));
            frm.add_custom_button(__("Settle Miner Account"), () => {
                frappe.new_doc("Mineral Settlement", {
                    company: frm.doc.company,
                    support_agreement: frm.doc.name,
                    miner_customer: frm.doc.customer,
                    miner_supplier: frm.doc.supplier,
                    mine: frm.doc.mine,
                    currency: frm.doc.currency,
                });
            }, __("Create"));
        }
    },
});
