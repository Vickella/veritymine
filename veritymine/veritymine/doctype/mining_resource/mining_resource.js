frappe.ui.form.on("Mining Resource", {
    setup(frm) {
        if (window.veritymine && veritymine.setup_mine_filters) {
            veritymine.setup_mine_filters(frm, {
                branch: "owning_branch",
                mine: "mine",
                mining_claim: "mining_claim",
            });
        }
        frm.set_query("processing_facility", () => ({
            filters: frm.doc.company ? { company: frm.doc.company } : {},
        }));
        frm.set_query("service_item", () => ({
            filters: { is_stock_item: 0, disabled: 0 },
        }));
        frm.set_query("default_income_account", () => ({
            filters: {
                company: frm.doc.company || undefined,
                root_type: "Income",
                is_group: 0,
            },
        }));
    },

    refresh(frm) {
        if (frm.is_new()) return;
        const t = frm.doc.resource_type;
        if (["Shaft", "Mining Pit", "Mining Block"].includes(t)) {
            frm.add_custom_button(__("Record Production"), () => {
                frappe.new_doc("Mine Production Log", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.owning_branch,
                    business_unit: frm.doc.business_unit,
                    resource: frm.doc.name,
                    working_area: frm.doc.linked_working_area || undefined,
                    mineral: frm.doc.primary_mineral || undefined,
                });
            }, __("Actions"));
        }
        if (["Tank", "Boiler", "Crusher", "Roundmill", "Ball Mill", "Processing Facility"].includes(t)) {
            frm.add_custom_button(__("Record Processing"), () => {
                frappe.new_doc("Mineral Processing Log", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                    branch: frm.doc.owning_branch,
                    business_unit: frm.doc.business_unit,
                    resource: frm.doc.name,
                    processing_plant: frm.doc.linked_processing_plant || undefined,
                });
            }, __("Actions"));
        }
        if (frm.doc.hire_eligible) {
            frm.add_custom_button(__("Book Resource"), () => {
                frappe.new_doc("Equipment Hire Agreement", {
                    company: frm.doc.company,
                    mine: frm.doc.mine,
                });
            }, __("Actions"));
        }
    },

    mine(frm) {
        if (!frm.doc.mine) return;
        frappe.db.get_value("Mine", frm.doc.mine, ["company", "branch"], (r) => {
            if (!r) return;
            if (r.company && !frm.doc.company) frm.set_value("company", r.company);
            if (r.branch && !frm.doc.owning_branch) frm.set_value("owning_branch", r.branch);
        });
    },

    capacity_category(frm) {
        const map = { "30 Tonne": 30, "50 Tonne": 50, "80 Tonne": 80 };
        if (map[frm.doc.capacity_category]) {
            frm.set_value("capacity", map[frm.doc.capacity_category]);
            frm.set_value("capacity_uom", "Tonne");
        }
    },
});
