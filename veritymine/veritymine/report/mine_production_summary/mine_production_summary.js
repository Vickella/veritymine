frappe.query_reports["Mine Production Summary"] = {
    filters: [
        { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
        { fieldname: "mine", label: __("Mine"), fieldtype: "Link", options: "Mine" },
        { fieldname: "mineral", label: __("Mineral"), fieldtype: "Link", options: "Mineral" },
        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
    ],
};
