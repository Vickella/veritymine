frappe.ui.form.on("Mine Company Settings", {
    refresh(frm) {
        if (frm.doc.company) {
            const company = frm.doc.company;
            const wh_fields = [
                "default_ore_warehouse",
                "default_wip_warehouse",
                "default_finished_mineral_warehouse",
                "default_consumables_warehouse",
                "default_fuel_warehouse",
                "third_party_custody_warehouse",
            ];
            wh_fields.forEach((f) => {
                frm.set_query(f, () => ({ filters: { company: company, is_group: 0 } }));
            });
            frm.set_query("default_cost_center", () => ({ filters: { company: company, is_group: 0 } }));

            const acc_fields = [
                "ore_inventory_account",
                "processing_wip_account",
                "finished_mineral_inventory_account",
                "production_cost_clearing_account",
                "mine_production_expense_account",
                "cost_of_mineral_sales_account",
                "mineral_sales_account",
                "equipment_hire_revenue_account",
                "processing_revenue_account",
                "agency_commission_revenue_account",
                "miner_proceeds_payable_account",
                "rental_security_deposit_account",
                "settlement_clearing_account",
                "royalties_payable_account",
                "royalties_expense_account",
            ];
            acc_fields.forEach((f) => {
                frm.set_query(f, () => ({ filters: { company: company, is_group: 0 } }));
            });
        }

        if (!frm.is_new() && frm.doc.company) {
            frm.add_custom_button(__("Auto-Provision Default Accounts & Warehouses"), () => {
                frappe.confirm(
                    __(
                        "This will create only missing VerityMine warehouses and accounts for {0} without overwriting existing Chart of Accounts structures. Proceed?",
                        [frm.doc.company]
                    ),
                    () => {
                        frappe.call({
                            method: "veritymine.setup.company_setup.provision_company_setup",
                            args: { company: frm.doc.company },
                            freeze: true,
                            callback(r) {
                                if (!r.exc) {
                                    frappe.show_alert({
                                        message: __("Company mining setup provisioned."),
                                        indicator: "green",
                                    });
                                    frm.reload_doc();
                                }
                            },
                        });
                    }
                );
            }, __("Actions"));
        }
    },
});

