frappe.ui.form.on("VerityMine Settings", {
    refresh(frm) {
        frm.add_custom_button(__("Company Accounting & Warehouses"), () => {
            frappe.set_route("List", "Mine Company Settings");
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
