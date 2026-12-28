// VerityMine Global Client Helpers
frappe.provide("veritymine");

veritymine.setup_mine_filters = function (frm, fields) {
    // Dynamically filter mine- and branch-scoped link fields on any form
    const company = frm.doc.company;
    const mine = frm.doc.mine;
    const branch = frm.doc.branch;

    if (fields.branch) {
        frm.set_query(fields.branch, () => ({
            filters: company ? { custom_company: company } : {},
        }));
    }
    if (fields.mine) {
        frm.set_query(fields.mine, () => {
            const filters = {};
            if (company) filters.company = company;
            if (branch) filters.branch = branch;
            return { filters };
        });
    }
    if (fields.resource) {
        frm.set_query(fields.resource, () => {
            const filters = {};
            if (company) filters.company = company;
            if (branch) filters.owning_branch = branch;
            if (mine) filters.mine = mine;
            return { filters };
        });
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
            if (branch) filters.branch = branch;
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
            if (branch) filters.branch = branch;
            return { filters };
        });
    }
    if (fields.equipment) {
        frm.set_query(fields.equipment, () => {
            const filters = {};
            if (company) filters.company = company;
            if (branch) filters.owning_branch = branch;
            return { filters };
        });
    }
};

veritymine.show_batch_genealogy = function (batch_no) {
    if (!batch_no) return;
    frappe.call({
        method: "veritymine.api.traceability.get_batch_genealogy",
        args: { batch_no },
        callback(r) {
            const g = r.message || {};
            const rows = (g.upstream || []).map((u) => `
                <tr>
                    <td>${frappe.utils.escape_html(u.processing_log || "")}</td>
                    <td>${frappe.utils.escape_html(u.processing_stage || "")}</td>
                    <td>${frappe.utils.escape_html(u.resource || u.processing_plant || "")}</td>
                    <td>${frappe.utils.escape_html(u.input_batch || "")}</td>
                    <td class="text-right">${flt(u.input_qty)}</td>
                </tr>
            `).join("");
            const html = `
                <p><strong>Batch:</strong> ${frappe.utils.escape_html(batch_no)}</p>
                <table class="table table-bordered table-condensed">
                    <thead><tr><th>Log</th><th>Stage</th><th>Resource</th><th>Input Batch</th><th class="text-right">Qty</th></tr></thead>
                    <tbody>${rows || "<tr><td colspan='5' class='text-muted'>No upstream processing records.</td></tr>"}</tbody>
                </table>
            `;
            frappe.msgprint({ title: __("Batch Genealogy"), message: html, wide: true });
        },
    });
};

