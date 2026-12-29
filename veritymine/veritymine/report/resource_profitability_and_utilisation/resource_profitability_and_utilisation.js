frappe.query_reports["Resource Profitability and Utilisation"] = {
    filters: [
        { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
        { fieldname: "owning_branch", label: __("Branch"), fieldtype: "Link", options: "Branch" },
        { fieldname: "business_unit", label: __("Business Unit"), fieldtype: "Link", options: "Business Unit" },
        { fieldname: "mine", label: __("Mine"), fieldtype: "Link", options: "Mine" },
        {
            fieldname: "resource_type",
            label: __("Resource Type"),
            fieldtype: "Select",
            options: "\nShaft\nMining Pit\nMining Block\nTank\nBoiler\nCrusher\nRoundmill\nBall Mill\nPump\nGenerator\nCompressor\nExcavator\nTruck\nProcessing Facility\nOther",
        },
        {
            fieldname: "capacity_category",
            label: __("Size / Capacity Category"),
            fieldtype: "Select",
            options: "\n30 Tonne\n50 Tonne\n80 Tonne\nStandard\nCustom",
            depends_on: "eval:['Tank','Boiler','Crusher','Roundmill','Ball Mill','Processing Facility',''].includes(doc.resource_type || '')",
        },
        { fieldname: "min_capacity", label: __("Min Capacity"), fieldtype: "Float" },
        { fieldname: "max_capacity", label: __("Max Capacity"), fieldtype: "Float" },
        { fieldname: "resource", label: __("Resource"), fieldtype: "Link", options: "Mining Resource" },
        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date", default: frappe.datetime.month_start() },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.month_end() },
    ],
    formatter(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (data && data.name && ["direct_income", "direct_expense", "net_contribution"].includes(column.fieldname)) {
            const comp = encodeURIComponent(frappe.query_report.get_filter_value("company") || "");
            const res = encodeURIComponent(data.name);
            const fd = encodeURIComponent(frappe.query_report.get_filter_value("from_date") || "");
            const td = encodeURIComponent(frappe.query_report.get_filter_value("to_date") || "");
            if (column.fieldname === "direct_expense") {
                return `<a href="/app/query-report/Expense%20Analysis?company=${comp}&resource=${res}&from_date=${fd}&to_date=${td}">${value}</a>`;
            }
            return `<a href="/app/query-report/General%20Ledger?company=${comp}&resource=${res}&from_date=${fd}&to_date=${td}">${value}</a>`;
        }
        return value;
    },
};
