frappe.ui.form.on("Mining Support Agreement", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, { mine: "mine", project: "project" });
        if (frm.doc.docstatus === 1) {
            frm.add_custom_button(__("Refresh Ledger Balances"), () => {
                frappe.call({
                    method: "veritymine.veritymine.doctype.mining_support_agreement.mining_support_agreement.get_agreement_balances",
                    args: { agreement_name: frm.doc.name },
                    callback(r) {
                        if (!r.exc) frm.reload_doc();
                    },
                });
            }, __("Actions"));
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
