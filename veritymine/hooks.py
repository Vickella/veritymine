app_name = "veritymine"
app_title = "VerityMine"
app_publisher = "VerityCore Consultancy (Private) Limited"
app_description = "Integrated Mining, Mineral Processing, Equipment Hire and Financial Management System"
app_email = "devs@veritycore.co.zw"
app_license = "Proprietary"
app_version = "0.1.0"

required_apps = ["erpnext"]

# Includes in <head>
app_include_css = "/assets/veritymine/css/veritymine.css"
app_include_js = "/assets/veritymine/js/veritymine.js"

# Installation & Migration
after_install = "veritymine.setup.install.after_install"
after_migrate = ["veritymine.setup.install.after_migrate"]
before_uninstall = "veritymine.setup.install.before_uninstall"

# Document Events
doc_events = {
    "Project": {
        "validate": "veritymine.api.validators.validate_mining_project",
    },
    "Stock Entry": {
        "validate": "veritymine.api.validators.validate_mining_stock_entry",
    },
    "Sales Invoice": {
        "validate": "veritymine.api.validators.validate_mining_sales_invoice",
        "on_cancel": "veritymine.api.validators.on_cancel_mining_sales_invoice",
    },
    "Purchase Invoice": {
        "validate": "veritymine.api.validators.validate_mining_purchase_invoice",
    },
    "Purchase Order": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Purchase Receipt": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Sales Order": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Delivery Note": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "POS Invoice": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Material Request": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Journal Entry": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Payment Entry": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Asset": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Asset Movement": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Asset Repair": {
        "validate": "veritymine.api.validators.validate_native_mining_dimensions",
    },
    "Quality Inspection": {
        "validate": "veritymine.api.validators.validate_mining_quality_inspection",
    },
    "Mine Production Log": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Processing Log": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Assay": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Dispatch": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Custody Receipt": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Settlement": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Equipment Hire Agreement": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Equipment Hire Log": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Equipment Operation Log": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Gold Market Price": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Movement": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mineral Reconciliation": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mining Accounting Entry": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mining Compliance Record": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Mining Incident": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
    "Weighbridge Ticket": {"before_save": "veritymine.utils.title_service.set_human_readable_title"},
}

# Scheduled Tasks
scheduler_events = {
    "daily": [
        "veritymine.api.scheduler.check_compliance_deadlines",
        "veritymine.api.scheduler.check_overdue_equipment_hires",
        "veritymine.api.scheduler.send_mine_diary_reminders",
        "veritymine.api.scheduler.mark_stale_gold_prices",
    ],
    "cron": {
        "*/5 * * * *": [
            "veritymine.api.gold_prices.scheduled_sync_gold_prices",
        ]
    },
}

# Extension points for VerityCore ecosystem (optional integrations)
veritymine_integrations = {
    "verity_ai": "veritymine.api.integrations.get_verity_ai_context",
    "verity_guard": "veritymine.api.integrations.get_verity_guard_audit_hooks",
    "verity_tax": "veritymine.api.integrations.get_verity_tax_hooks",
    "verity_payroll": "veritymine.api.integrations.get_verity_payroll_hooks",
}

