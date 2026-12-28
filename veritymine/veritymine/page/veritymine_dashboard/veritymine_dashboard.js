frappe.pages["veritymine-dashboard"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __("VerityMine Executive & Operational Dashboard"),
        single_column: true,
    });

    page.set_primary_action(__("Refresh Gold Prices"), () => {
        frappe.call({
            method: "veritymine.api.gold_prices.refresh_gold_prices_now",
            freeze: true,
            freeze_message: __("Fetching live International Gold Spot price..."),
            callback(r) {
                const res = r.message || {};
                if (res.status === "error") {
                    frappe.msgprint({
                        title: __("Gold Price Feed Unavailable"),
                        indicator: "orange",
                        message: __("Could not reach provider; retaining last valid price. Error: {0}", [res.error || "Unknown"]),
                    });
                } else {
                    frappe.show_alert({
                        message: __("Gold Spot updated: {0} / oz ({1})", [format_currency(res.price_per_troy_oz || 0, "USD"), res.status]),
                        indicator: "green",
                    });
                }
                load_dashboard();
            },
        });
    });
    page.set_secondary_action(__("Refresh"), () => load_dashboard());
    page.add_inner_button(__("Manual Gold Price Entry"), () => frappe.new_doc("Gold Market Price"));
    page.add_inner_button(__("Gold Price History"), () => frappe.set_route("List", "Gold Market Price"));
    page.add_inner_button(__("Resource Register"), () => frappe.set_route("List", "Mining Resource"));
    page.add_inner_button(__("Branch & BU P&L"), () => frappe.set_route("query-report", "Branch and BU Profitability"));
    page.add_inner_button(__("Resource Profitability"), () => frappe.set_route("query-report", "Resource Profitability and Utilisation"));

    const f_company = page.add_field({ label: __("Company"), fieldtype: "Link", options: "Company", fieldname: "company", default: frappe.defaults.get_user_default("Company"), change: () => load_dashboard() });
    const f_branch = page.add_field({ label: __("Branch"), fieldtype: "Link", options: "Branch", fieldname: "branch", change: () => load_dashboard() });
    const f_bu = page.add_field({ label: __("Business Unit"), fieldtype: "Link", options: "Business Unit", fieldname: "business_unit", change: () => load_dashboard() });
    const f_mine = page.add_field({ label: __("Mine"), fieldtype: "Link", options: "Mine", fieldname: "mine", change: () => load_dashboard() });
    const f_from = page.add_field({ label: __("From Date"), fieldtype: "Date", fieldname: "from_date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -90), change: () => load_dashboard() });
    const f_to = page.add_field({ label: __("To Date"), fieldtype: "Date", fieldname: "to_date", default: frappe.datetime.get_today(), change: () => load_dashboard() });

    const $body = $('<div class="vm-dash-body" style="padding: 15px 0;"></div>').appendTo(page.main);

    function kpiCard(title, value, subtitle, route) {
        const cursor = route ? "cursor:pointer;" : "";
        const $card = $(`
            <div class="col-md-3 col-sm-6 mb-3">
                <div class="frappe-card p-3 h-100" style="${cursor}">
                    <div class="text-muted small text-uppercase">${frappe.utils.escape_html(title)}</div>
                    <div class="h4 mt-1 mb-1 font-weight-bold">${frappe.utils.escape_html(String(value))}</div>
                    <div class="text-muted small">${frappe.utils.escape_html(subtitle || "")}</div>
                </div>
            </div>
        `);
        if (route) {
            $card.on("click", () => frappe.set_route(...route));
        }
        return $card;
    }

    function render(data) {
        $body.empty();
        const curr = data.currency || "USD";
        const fmtC = (v) => format_currency(v || 0, curr);

        // 1. Gold Market Prices Section
        $body.append(`<h5 class="mb-2">${__("Gold Market Prices")} <small class="text-muted">(${__("External Reference — Independent of Branch Filters")})</small></h5>`);
        const $gpRow = $('<div class="row mb-3"></div>').appendTo($body);
        if (!data.gold_prices || !data.gold_prices.length) {
            $gpRow.append(`
                <div class="col-12">
                    <div class="frappe-card p-3 text-muted">
                        ${__("No approved Gold Market Price records found. Use 'Update Gold Prices' to record an approved Fidelity, LBMA, or Spot reference price.")}
                    </div>
                </div>
            `);
        } else {
            data.gold_prices.forEach((gp) => {
                const badge = gp.is_stale
                    ? `<span class="indicator-pill red">${__("Stale")}</span>`
                    : `<span class="indicator-pill green">${__("Current")}</span>`;
                const modeBadge = `<span class="indicator-pill ${gp.entry_mode === "Automated" ? "blue" : "grey"}">${frappe.utils.escape_html(gp.entry_mode || "Manual")}</span>`;
                const chg = flt(gp.price_change);
                const chgPct = flt(gp.price_change_pct);
                const deltaHtml = chg !== 0
                    ? `<span class="${chg > 0 ? "text-success" : "text-danger"} small ml-2">${chg > 0 ? "▲" : "▼"} ${format_currency(Math.abs(chg), gp.currency || "USD")}/g (${chgPct.toFixed(2)}%)</span>`
                    : `<span class="text-muted small ml-2">0.00%</span>`;
                const catLabel = gp.pricing_category && gp.pricing_category !== "Spot" ? ` · ${frappe.utils.escape_html(gp.pricing_category)}` : "";
                const retText = gp.retrieved_at ? ` · ${__("Synced")}: ${frappe.datetime.str_to_user(gp.retrieved_at)}` : "";
                $gpRow.append(`
                    <div class="col-md-4 col-sm-6 mb-3">
                        <div class="frappe-card p-3 h-100" style="cursor:pointer;" onclick="frappe.set_route('List','Gold Market Price')">
                            <div class="d-flex justify-content-between align-items-center">
                                <strong>${frappe.utils.escape_html(gp.price_source)}${catLabel}</strong>
                                <div>${modeBadge} ${badge}</div>
                            </div>
                            <div class="h4 mt-2 mb-1">${format_currency(gp.price_per_gram || 0, gp.currency || "USD")} <small class="text-muted">/ g</small>${deltaHtml}</div>
                            <div class="text-muted small">${format_currency(gp.price_per_troy_oz || 0, gp.currency || "USD")} / oz</div>
                            <div class="text-muted small mt-1">${__("Published")}: ${frappe.datetime.str_to_user(gp.provider_updated_at || gp.price_date || "")}${retText}</div>
                        </div>
                    </div>
                `);
            });
        }

        // 2. Financial Performance
        const fin = data.financials || {};
        $body.append(`<h5 class="mb-2 mt-2">${__("Financial Performance (GL)")}</h5>`);
        const $finRow = $('<div class="row mb-3"></div>').appendTo($body);
        $finRow.append(kpiCard(__("Total Revenue"), fmtC(fin.total_revenue), __("All income accounts"), ["query-report", "Branch and BU Profitability"]));
        $finRow.append(kpiCard(__("Gold Sales Revenue"), fmtC(fin.gold_sales_revenue), __("Mineral sales"), ["List", "Mineral Dispatch"]));
        $finRow.append(kpiCard(__("Equipment Hire Revenue"), fmtC(fin.equipment_hire_revenue), __("Rental billing"), ["List", "Equipment Hire Agreement"]));
        $finRow.append(kpiCard(__("Processing Revenue"), fmtC(fin.processing_revenue), __("Third-party & service"), ["List", "Mineral Processing Log"]));
        $finRow.append(kpiCard(__("Operating Expenses"), fmtC(fin.operating_expenses), __("GL Expenses"), ["query-report", "Resource Profitability and Utilisation"]));
        $finRow.append(kpiCard(__("Operating Profit"), fmtC(fin.operating_profit), __("Revenue - Expenses"), ["query-report", "Branch and BU Profitability"]));
        $finRow.append(kpiCard(__("Outstanding Receivables"), fmtC(fin.outstanding_receivables), __("Unpaid Sales Invoices"), ["List", "Sales Invoice"]));
        $finRow.append(kpiCard(__("Outstanding Miner Payables"), fmtC(fin.outstanding_miner_payables), __("Proceeds payable"), ["List", "Mineral Settlement"]));

        // 3. Mining & Resource Availability
        const op = data.operations || {};
        $body.append(`<h5 class="mb-2 mt-2">${__("Mining Operations & Resource Availability")}</h5>`);
        const $opRow = $('<div class="row mb-3"></div>').appendTo($body);
        $opRow.append(kpiCard(__("Active Mines"), op.active_mines || 0, `${__("Active Shafts")}: ${op.active_shafts || 0}`, ["List", "Mine"]));
        $opRow.append(kpiCard(__("Ore Extracted"), flt(op.ore_extracted, 2), __("Accepted qty"), ["List", "Mine Production Log"]));
        $opRow.append(kpiCard(__("Ore Processed / Recovered"), `${flt(op.ore_processed, 2)} / ${flt(op.gold_recovered, 2)}`, __("Input / Output qty"), ["List", "Mineral Processing Log"]));
        $opRow.append(kpiCard(__("Gold Dispatched"), flt(op.gold_dispatched, 2), __("Submitted dispatches"), ["List", "Mineral Dispatch"]));
        $opRow.append(kpiCard(__("Available Tanks"), op.available_tanks || 0, `${__("Occupied")}: ${op.occupied_tanks || 0}`, ["List", "Mining Resource", { resource_type: "Tank" }]));
        $opRow.append(kpiCard(__("Active Boilers"), op.active_boilers || 0, __("Processing boilers"), ["List", "Mining Resource", { resource_type: "Boiler" }]));
        $opRow.append(kpiCard(__("Equipment on Hire"), op.equipment_on_hire || 0, __("Active agreements"), ["List", "Equipment Hire Agreement"]));
        $opRow.append(kpiCard(__("Under Maintenance"), op.under_maintenance || 0, __("Unavailable resources"), ["List", "Mining Resource", { availability_status: "Under Maintenance" }]));

        // 4. Analytical Charts
        $body.append(`<h5 class="mb-2 mt-2">${__("Analytical Charts")}</h5>`);
        const $chRow = $('<div class="row"></div>').appendTo($body);
        const $c0 = $('<div class="col-md-12 mb-3"><div class="frappe-card p-3"><h6>' + __("Gold Market Price Trend (USD / g)") + '</h6><div class="vm-chart-gold"></div></div></div>').appendTo($chRow);
        const $c1 = $('<div class="col-md-6 mb-3"><div class="frappe-card p-3"><h6>' + __("Profitability by Branch") + '</h6><div class="vm-chart-branch"></div></div></div>').appendTo($chRow);
        const $c2 = $('<div class="col-md-6 mb-3"><div class="frappe-card p-3"><h6>' + __("Revenue by Business Unit") + '</h6><div class="vm-chart-bu"></div></div></div>').appendTo($chRow);

        const gh = data.gold_history || [];
        if (gh.length) {
            new frappe.Chart($c0.find(".vm-chart-gold")[0], {
                type: "line",
                height: 220,
                data: {
                    labels: gh.map((r) => String(r.price_date || "").slice(0, 16)),
                    datasets: [{ name: __("USD / Gram"), values: gh.map((r) => flt(r.price_per_gram, 4)) }],
                },
            });
        } else {
            $c0.find(".vm-chart-gold").html(`<p class="text-muted small">${__("No historical gold market prices recorded yet.")}</p>`);
        }

        const br = (data.charts && data.charts.branch_profitability) || [];
        if (br.length) {
            new frappe.Chart($c1.find(".vm-chart-branch")[0], {
                type: "bar",
                height: 240,
                data: {
                    labels: br.map((r) => r.label),
                    datasets: [
                        { name: __("Income"), values: br.map((r) => flt(r.income)) },
                        { name: __("Expense"), values: br.map((r) => flt(r.expense)) },
                    ],
                },
            });
        } else {
            $c1.find(".vm-chart-branch").html(`<p class="text-muted small">${__("No Branch GL entries for the selected period.")}</p>`);
        }

        const bu = (data.charts && data.charts.bu_revenue) || [];
        if (bu.length) {
            new frappe.Chart($c2.find(".vm-chart-bu")[0], {
                type: "bar",
                height: 240,
                data: {
                    labels: bu.map((r) => r.label),
                    datasets: [{ name: __("Income"), values: bu.map((r) => flt(r.income)) }],
                },
            });
        } else {
            $c2.find(".vm-chart-bu").html(`<p class="text-muted small">${__("No Business Unit revenue entries for the selected period.")}</p>`);
        }
    }

    function load_dashboard() {
        frappe.call({
            method: "veritymine.veritymine.page.veritymine_dashboard.veritymine_dashboard.get_dashboard_data",
            args: {
                company: f_company.get_value(),
                branch: f_branch.get_value(),
                business_unit: f_bu.get_value(),
                mine: f_mine.get_value(),
                from_date: f_from.get_value(),
                to_date: f_to.get_value(),
            },
            freeze: true,
            callback(r) {
                if (r.message) render(r.message);
            },
        });
    }

    load_dashboard();
};
