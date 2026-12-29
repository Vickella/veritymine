frappe.query_reports["Branch and BU Profitability"] = {
    filters: [
        { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date", default: frappe.datetime.month_start() },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.month_end() },
    ],
    formatter(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (data && data.branch && data.business_unit && ["total_income", "total_expense", "net_profit"].includes(column.fieldname)) {
            const comp = encodeURIComponent(data.company || "");
            const br = encodeURIComponent(data.branch);
            const bu = encodeURIComponent(data.business_unit);
            return `<a href="/app/query-report/Resource%20Profitability%20and%20Utilisation?company=${comp}&owning_branch=${br}&business_unit=${bu}">${value}</a>`;
        }
        return value;
    },
};
