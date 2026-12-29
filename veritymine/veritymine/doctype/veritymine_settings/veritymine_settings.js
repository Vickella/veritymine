frappe.ui.form.on("VerityMine Settings", {
    setup(frm) {
        const company_filter = (doc, cdt, cdn) => {
            const row = locals[cdt][cdn];
            return { filters: row.company ? { company: row.company } : {} };
        };
        frm.set_query("default_cost_center", "company_configurations", company_filter);
        [
            "default_ore_warehouse", "default_wip_warehouse", "default_finished_mineral_warehouse",
            "default_consumables_warehouse", "default_fuel_warehouse", "third_party_custody_warehouse",
            "ore_inventory_account", "processing_wip_account", "finished_mineral_inventory_account",
            "production_cost_clearing_account", "mine_production_expense_account", "cost_of_mineral_sales_account",
            "mineral_sales_account", "equipment_hire_revenue_account", "processing_revenue_account",
            "agency_commission_revenue_account", "miner_proceeds_payable_account",
            "rental_security_deposit_account", "settlement_clearing_account",
            "royalties_payable_account", "royalties_expense_account",
        ].forEach((fn) => frm.set_query(fn, "company_configurations", company_filter));
    },

    refresh(frm) {
        frm.add_custom_button(__("Provision Company Defaults"), () => {
            frappe.prompt([
                { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frm.doc.default_company, reqd: 1 },
            ], (vals) => {
                frappe.call({
                    method: "veritymine.setup.company_setup.provision_company_setup",
                    args: { company: vals.company },
                    freeze: true,
                    callback(r) {
                        if (!r.exc) {
                            frappe.show_alert({ message: __("Company defaults provisioned in VerityMine Settings."), indicator: "green" });
                            frm.reload_doc();
                        }
                    },
                });
            }, __("Provision Company Configuration"), __("Provision"));
        }, __("Configure"));

        frm.add_custom_button(__("Manage Workspace Visibility"), () => {
            frappe.call({
                method: "veritymine.setup.workspace_config.manage_workspace_visibility",
                freeze: true,
                callback(r) {
                    if (!r.exc) {
                        frappe.show_alert({
                            message: __("Workspace visibility rules synced and applied."),
                            indicator: "green",
                        });
                        frm.reload_doc();
                    }
                },
            });
        }, __("Workspace"));

        frm.add_custom_button(__("Restore Default Workspace Visibility"), () => {
            frappe.confirm(
                __(
                    "Restore all workspaces to their original pre-VerityMine visibility and disable the Mining Workspace Profile?"
                ),
                () => {
                    frappe.call({
                        method: "veritymine.setup.workspace_config.restore_default_workspace_visibility",
                        freeze: true,
                        callback(r) {
                            if (!r.exc) {
                                frappe.show_alert({
                                    message: __("Default workspace visibility restored."),
                                    indicator: "blue",
                                });
                                frm.reload_doc();
                            }
                        },
                    });
                }
            );
        }, __("Workspace"));
    },
});
