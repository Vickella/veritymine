// VerityMine Global Client Helpers
frappe.provide("veritymine");

veritymine.setup_mine_filters = function (frm, fields) {
    // Dynamically filter mine-scoped link fields on any form
    const company = frm.doc.company;
    const mine = frm.doc.mine;

    if (fields.mine) {
        frm.set_query(fields.mine, () => ({
            filters: company ? { company: company } : {},
        }));
    }
    if (fields.mining_claim) {
        frm.set_query(fields.mining_claim, () => {
            const filters = {};
            if (company) filters.company = company;
            if (mine) filters.mine = mine;
            return { filters };
        });
    }
    if (fields.project) {
        frm.set_query(fields.project, () => ({
            query: "veritymine.api.filters.get_mining_projects",
            filters: {
                company: company || "",
                mine: mine || "",
            },
        }));
    }
    if (fields.working_area) {
        frm.set_query(fields.working_area, () => {
            const filters = {};
            if (company) filters.company = company;
            if (mine) filters.mine = mine;
            return { filters };
        });
    }
    if (fields.stockpile) {
        frm.set_query(fields.stockpile, () => {
            const filters = {};
            if (company) filters.company = company;
            if (mine) filters.mine = mine;
            return { filters };
        });
    }
    if (fields.processing_plant) {
        frm.set_query(fields.processing_plant, () => {
            const filters = {};
            if (company) filters.company = company;
            if (mine) filters.mine = mine;
            return { filters };
        });
    }
    if (fields.equipment) {
        frm.set_query(fields.equipment, () => {
            const filters = {};
            if (company) filters.company = company;
            return { filters };
        });
    }
};

