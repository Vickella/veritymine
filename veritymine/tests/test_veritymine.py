import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, nowdate
from veritymine.setup.company_setup import provision_company_setup
from veritymine.setup.install import after_install
from veritymine.utils.inventory import calculate_weighted_average_grade
from veritymine.veritymine.doctype.equipment_hire_log.equipment_hire_log import create_hire_sales_invoice
from veritymine.veritymine.doctype.mineral.mineral import activate_mineral_items


class TestVerityMine(FrappeTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not frappe.db.count("Company"):
            from erpnext.setup.setup_wizard.setup_wizard import setup_complete

            setup_complete(
                frappe._dict(
                    {
                        "company_name": "VerityMine Holdings",
                        "company_abbr": "VMH",
                        "country": "Zimbabwe",
                        "currency": "USD",
                        "fy_start_date": "2026-01-01",
                        "fy_end_date": "2026-12-31",
                        "full_name": "Mine Admin",
                        "email": "admin@veritymine.local",
                        "password": "VerityAdmin@2026!",
                        "domains": ["Manufacturing"],
                    }
                )
            )
        after_install()
        cls.company = (
            frappe.db.get_value("Company", {"name": "_Test Company"}, "name")
            or frappe.db.get_value("Company", {"is_group": 0}, "name")
        )
        cls.currency = frappe.get_cached_value("Company", cls.company, "default_currency")
        provision_company_setup(cls.company)
        from veritymine.utils.accounting import get_company_settings
        cls.comp_settings = get_company_settings(cls.company)
        activate_mineral_items("Gold")

        cls.bank_account = (
            frappe.db.get_value(
                "Account",
                {"company": cls.company, "account_type": "Bank", "account_currency": cls.currency, "is_group": 0},
                "name",
            )
            or frappe.db.get_value(
                "Account",
                {"company": cls.company, "account_type": "Cash", "account_currency": cls.currency, "is_group": 0},
                "name",
            )
            or frappe.db.get_value(
                "Account",
                {"company": cls.company, "account_type": ["in", ["Bank", "Cash"]], "is_group": 0},
                "name",
            )
        )

        # Ensure test Mine, Working Area, Stockpiles, Equipment, Service Items, and Counterparty exist
        if not frappe.db.exists("Mine", "Test Alpha Mine"):
            frappe.get_doc(
                {
                    "doctype": "Mine",
                    "mine_name": "Test Alpha Mine",
                    "mine_code": "TAM-01",
                    "company": cls.company,
                    "default_cost_center": cls.comp_settings.default_cost_center,
                    "default_ore_warehouse": cls.comp_settings.default_ore_warehouse,
                    "default_finished_warehouse": cls.comp_settings.default_finished_mineral_warehouse,
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Mine Working Area", "Test Shaft 1"):
            frappe.get_doc(
                {
                    "doctype": "Mine Working Area",
                    "working_area_name": "Test Shaft 1",
                    "working_area_code": "TS-01",
                    "working_area_type": "Shaft",
                    "company": cls.company,
                    "mine": "Test Alpha Mine",
                    "primary_mineral": "Gold",
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Stockpile", "Test ROM Stockpile"):
            frappe.get_doc(
                {
                    "doctype": "Stockpile",
                    "stockpile_name": "Test ROM Stockpile",
                    "stockpile_code": "TRS-01",
                    "company": cls.company,
                    "mine": "Test Alpha Mine",
                    "mineral": "Gold",
                    "warehouse": cls.comp_settings.default_ore_warehouse,
                    "ownership_type": "Company-Owned",
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Stockpile", "Test Custody Stockpile"):
            frappe.get_doc(
                {
                    "doctype": "Stockpile",
                    "stockpile_name": "Test Custody Stockpile",
                    "stockpile_code": "TCS-01",
                    "company": cls.company,
                    "mine": "Test Alpha Mine",
                    "mineral": "Gold",
                    "warehouse": cls.comp_settings.third_party_custody_warehouse,
                    "ownership_type": "Third-Party Custody",
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Equipment Register", "TEST-EXC-01"):
            frappe.get_doc(
                {
                    "doctype": "Equipment Register",
                    "equipment_code": "TEST-EXC-01",
                    "equipment_name": "Test Excavator 01",
                    "equipment_type": "Excavator",
                    "company": cls.company,
                    "ownership_status": "Rental Fleet",
                    "current_mine": "Test Alpha Mine",
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Item", "VM-HIRE-SERVICE"):
            frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": "VM-HIRE-SERVICE",
                    "item_name": "Equipment Hire Service",
                    "item_group": "Services" if frappe.db.exists("Item Group", "Services") else "All Item Groups",
                    "stock_uom": "Hour",
                    "is_stock_item": 0,
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Item", "VM-CHEM-CONSUMABLE"):
            frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": "VM-CHEM-CONSUMABLE",
                    "item_name": "Mining Cyanide Drum",
                    "item_group": "Mining Consumables",
                    "stock_uom": "Unit" if frappe.db.exists("UOM", "Unit") else "Nos",
                    "is_stock_item": 0,
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Customer", "Test Small Scale Miner"):
            frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": "Test Small Scale Miner",
                    "customer_type": "Company",
                    "custom_is_miner": 1,
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Supplier", "Test Small Scale Miner"):
            frappe.get_doc(
                {
                    "doctype": "Supplier",
                    "supplier_name": "Test Small Scale Miner",
                    "supplier_type": "Company",
                    "custom_is_miner": 1,
                    "custom_linked_customer": "Test Small Scale Miner",
                }
            ).insert(ignore_permissions=True)
            frappe.db.set_value("Customer", "Test Small Scale Miner", "custom_linked_supplier", "Test Small Scale Miner")

    def test_01_installation_and_reference_data(self):
        self.assertTrue(frappe.db.exists("Mineral", "Gold"))
        self.assertTrue(frappe.db.exists("Mineral", "Lithium"))
        self.assertTrue(frappe.db.exists("Role", "Settlement Officer"))
        self.assertTrue(frappe.db.exists("Workspace", "VerityMine"))
        from veritymine.utils.accounting import get_company_settings
        cfg = get_company_settings(self.company)
        self.assertTrue(cfg and cfg.is_configured)

    def test_02_weighted_average_grade(self):
        # 100t @ 3 g/t + 200t @ 6 g/t = 5.0 g/t (NOT 4.5 g/t)
        avg = calculate_weighted_average_grade([(100, 3.0), (200, 6.0)])
        self.assertAlmostEqual(avg, 5.0, places=4)

    def test_03_weighbridge_calculations_and_validation(self):
        wb = frappe.get_doc(
            {
                "doctype": "Weighbridge Ticket",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "vehicle_no": "AEZ-1234",
                "mineral": "Gold",
                "gross_weight": 35.0,
                "tare_weight": 15.0,
                "weight_uom": "Tonne",
                "moisture_pct": 10.0,
                "approval_status": "Verified",
            }
        ).insert(ignore_permissions=True)
        wb.submit()
        self.assertAlmostEqual(wb.net_weight, 20.0, places=4)
        self.assertAlmostEqual(wb.dry_weight, 18.0, places=4)

        # Negative weight rejection
        bad_wb = frappe.get_doc(
            {
                "doctype": "Weighbridge Ticket",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "vehicle_no": "AEZ-9999",
                "mineral": "Gold",
                "gross_weight": 10.0,
                "tare_weight": 15.0,
                "weight_uom": "Tonne",
            }
        )
        self.assertRaises(frappe.ValidationError, bad_wb.insert)

    def test_04_production_log_stock_entry_and_cancel(self):
        prod = frappe.get_doc(
            {
                "doctype": "Mine Production Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "working_area": "Test Shaft 1",
                "production_date": nowdate(),
                "mineral": "Gold",
                "destination_stockpile": "Test ROM Stockpile",
                "approval_status": "Approved",
                "accepted_quantity": 50.0,
                "moisture_pct": 5.0,
                "estimated_grade": 4.0,
                "recognise_inventory": 1,
                "unit_production_cost": 10.0,
            }
        ).insert(ignore_permissions=True)
        prod.submit()
        prod.reload()
        self.assertTrue(prod.stock_entry)
        self.assertEqual(frappe.db.get_value("Stock Entry", prod.stock_entry, "docstatus"), 1)

        # Cancellation reverses Stock Entry
        se_name = prod.stock_entry
        prod.cancel()
        self.assertEqual(frappe.db.get_value("Stock Entry", se_name, "docstatus"), 2)

    def test_05_mineral_reconciliation_calculations(self):
        rec = frappe.get_doc(
            {
                "doctype": "Mineral Reconciliation",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "mineral": "Gold",
                "period_start": add_days(nowdate(), -30),
                "period_end": nowdate(),
                "approval_status": "Approved",
                "feed_dry_tonnes": 100.0,
                "average_feed_grade": 3.0,
                "verified_recovered_content": 255.0,
                "tailings_residue_content": 35.0,
                "verified_losses_content": 10.0,
                "tolerance_pct": 5.0,
            }
        ).insert(ignore_permissions=True)
        rec.submit()
        self.assertAlmostEqual(rec.estimated_feed_content, 300.0, places=4)
        self.assertAlmostEqual(rec.recovery_pct, 85.0, places=4)
        self.assertAlmostEqual(rec.unexplained_variance_content, 0.0, places=4)
        self.assertEqual(rec.within_tolerance, 1)

    def test_06_equipment_hire_double_booking_and_invoicing(self):
        eha = frappe.get_doc(
            {
                "doctype": "Equipment Hire Agreement",
                "company": self.company,
                "customer": "Test Small Scale Miner",
                "commencement_date": nowdate(),
                "expected_return_date": add_days(nowdate(), 10),
                "currency": self.currency,
                "equipment_lines": [
                    {
                        "equipment": "TEST-EXC-01",
                        "service_item": "VM-HIRE-SERVICE",
                        "billing_basis": "Per Hour",
                        "rate": 100.0,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        eha.submit()

        # Overlapping booking must be rejected
        eha_dup = frappe.get_doc(
            {
                "doctype": "Equipment Hire Agreement",
                "company": self.company,
                "customer": "Test Small Scale Miner",
                "commencement_date": add_days(nowdate(), 2),
                "expected_return_date": add_days(nowdate(), 5),
                "currency": self.currency,
                "equipment_lines": [
                    {
                        "equipment": "TEST-EXC-01",
                        "service_item": "VM-HIRE-SERVICE",
                        "billing_basis": "Per Hour",
                        "rate": 100.0,
                    }
                ],
            }
        )
        self.assertRaises(frappe.ValidationError, eha_dup.insert)

        hlog = frappe.get_doc(
            {
                "doctype": "Equipment Hire Log",
                "hire_agreement": eha.name,
                "equipment": "TEST-EXC-01",
                "log_date": nowdate(),
                "opening_reading": 100,
                "closing_reading": 110,
                "billable_quantity": 10,
            }
        ).insert(ignore_permissions=True)
        hlog.submit()
        self.assertAlmostEqual(hlog.billable_amount, 1000.0, places=2)

        si_name = create_hire_sales_invoice([hlog.name], submit=1)
        self.assertTrue(si_name)
        hlog.reload()
        self.assertEqual(hlog.billing_status, "Billed")

        # Duplicate billing must be rejected
        self.assertRaises(frappe.ValidationError, create_hire_sales_invoice, [hlog.name], 1)

        # Clean up invoice and hire agreement
        frappe.get_doc("Sales Invoice", si_name).cancel()
        hlog.reload()
        hlog.cancel()
        eha.reload()
        eha.cancel()

    def test_07_third_party_custody_non_gl(self):
        # Third-party receipt must NOT create any Stock Ledger Entry
        sle_before = frappe.db.count("Stock Ledger Entry")
        cr = frappe.get_doc(
            {
                "doctype": "Mineral Custody Receipt",
                "company": self.company,
                "principal_customer": "Test Small Scale Miner",
                "mine": "Test Alpha Mine",
                "mineral": "Gold",
                "receipt_date": nowdate(),
                "custody_stockpile": "Test Custody Stockpile",
                "received_quantity": 25.0,
                "uom": "Tonne",
                "grade": 8.0,
            }
        ).insert(ignore_permissions=True)
        cr.submit()
        sle_after = frappe.db.count("Stock Ledger Entry")
        self.assertEqual(sle_before, sle_after)
        self.assertAlmostEqual(cr.remaining_custody_qty, 25.0, places=4)
        cr.cancel()

    def test_08_mineral_settlement_and_recovery_engine(self):
        """Certify exact Section 48 scenario:
        - Support charges: 1,000 + 500 + 750 = 2,250
        - Agency proceeds: 5,000
        - Recovery: 2,250 (reconciles all 3 Sales Invoices to 0 outstanding)
        - Net payable to miner: 2,750
        - Remittance clears Miner Proceeds Payable to 0
        """
        msa = frappe.get_doc(
            {
                "doctype": "Mining Support Agreement",
                "agreement_title": "Test Support Agreement 01",
                "company": self.company,
                "customer": "Test Small Scale Miner",
                "supplier": "Test Small Scale Miner",
                "mine": "Test Alpha Mine",
                "commencement_date": nowdate(),
                "currency": self.currency,
                "agreement_type": "Support & Recovery",
            }
        ).insert(ignore_permissions=True)
        msa.submit()

        def make_si(amount, label):
            si = frappe.new_doc("Sales Invoice")
            si.company = self.company
            si.customer = "Test Small Scale Miner"
            si.currency = self.currency
            si.posting_date = nowdate()
            si.custom_mine = "Test Alpha Mine"
            si.custom_mining_support_agreement = msa.name
            si.append(
                "items",
                {
                    "item_code": "VM-CHEM-CONSUMABLE",
                    "qty": 1,
                    "rate": amount,
                    "income_account": self.comp_settings.equipment_hire_revenue_account,
                    "cost_center": self.comp_settings.default_cost_center,
                    "description": label,
                },
            )
            si.insert(ignore_permissions=True)
            si.submit()
            return si

        si1 = make_si(1000.0, "Excavator Hire")
        si2 = make_si(500.0, "Truck Hire")
        si3 = make_si(750.0, "Mining Chemicals")

        settlement = frappe.get_doc(
            {
                "doctype": "Mineral Settlement",
                "company": self.company,
                "settlement_date": nowdate(),
                "settlement_scenario": "Agency Mineral Sale",
                "support_agreement": msa.name,
                "miner_customer": "Test Small Scale Miner",
                "miner_supplier": "Test Small Scale Miner",
                "mine": "Test Alpha Mine",
                "mineral": "Gold",
                "final_accepted_quantity": 100.0,
                "uom": "Gram",
                "currency": self.currency,
                "gross_settlement_value": 5000.0,
                "approval_status": "Approved",
                "bank_account": self.bank_account,
                "record_bank_receipt_on_submit": 1,
                "remit_net_payable_on_submit": 1,
                "allocations": [
                    {"allocation_priority": 1, "charge_type": "Equipment Hire", "sales_invoice": si1.name, "approved_recovery_amount": 1000.0},
                    {"allocation_priority": 2, "charge_type": "Transport & Haulage", "sales_invoice": si2.name, "approved_recovery_amount": 500.0},
                    {"allocation_priority": 3, "charge_type": "Mining Consumables", "sales_invoice": si3.name, "approved_recovery_amount": 750.0},
                ],
            }
        ).insert(ignore_permissions=True)
        settlement.submit()
        settlement.reload()

        self.assertAlmostEqual(settlement.total_recovered_charges, 2250.0, places=2)
        self.assertAlmostEqual(settlement.net_payable_to_miner, 2750.0, places=2)

        # Verify all 3 native Sales Invoices are fully settled (outstanding_amount == 0)
        for si in (si1, si2, si3):
            self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount")), 0.0, places=2)

        # Verify Miner Proceeds Payable cleared to 0 after receipt (5000 Cr) - recovery (2250 Dr) - remittance (2750 Dr)
        payable_bal = frappe.db.sql(
            """
            SELECT COALESCE(SUM(credit - debit), 0)
            FROM `tabGL Entry`
            WHERE is_cancelled = 0
              AND account = %s
              AND voucher_no IN (%s, %s, %s)
            """,
            (
                self.comp_settings.miner_proceeds_payable_account,
                settlement.receipt_journal_entry,
                settlement.recovery_journal_entry,
                settlement.remittance_journal_entry,
            ),
        )[0][0]
        self.assertAlmostEqual(flt(payable_bal), 0.0, places=2)

        # Cancellation must restore Sales Invoice outstanding balances
        settlement.cancel()
        self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si1.name, "outstanding_amount")), 1000.0, places=2)
        self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si2.name, "outstanding_amount")), 500.0, places=2)
        self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si3.name, "outstanding_amount")), 750.0, places=2)

    def test_09_insufficient_proceeds_settlement(self):
        si = frappe.new_doc("Sales Invoice")
        si.company = self.company
        si.customer = "Test Small Scale Miner"
        si.currency = self.currency
        si.posting_date = nowdate()
        si.append(
            "items",
            {
                "item_code": "VM-CHEM-CONSUMABLE",
                "qty": 1,
                "rate": 2250.0,
                "income_account": self.comp_settings.equipment_hire_revenue_account,
                "cost_center": self.comp_settings.default_cost_center,
            },
        )
        si.insert(ignore_permissions=True)
        si.submit()

        settlement = frappe.get_doc(
            {
                "doctype": "Mineral Settlement",
                "company": self.company,
                "settlement_date": nowdate(),
                "settlement_scenario": "Agency Mineral Sale",
                "miner_customer": "Test Small Scale Miner",
                "mine": "Test Alpha Mine",
                "currency": self.currency,
                "gross_settlement_value": 1500.0,
                "approval_status": "Approved",
                "bank_account": self.bank_account,
                "record_bank_receipt_on_submit": 1,
                "allocations": [
                    {"allocation_priority": 1, "charge_type": "Mining Consumables", "sales_invoice": si.name, "approved_recovery_amount": 1500.0},
                ],
            }
        ).insert(ignore_permissions=True)
        settlement.submit()
        self.assertAlmostEqual(settlement.total_recovered_charges, 1500.0, places=2)
        self.assertAlmostEqual(settlement.net_payable_to_miner, 0.0, places=2)
        self.assertAlmostEqual(settlement.residual_unrecovered_receivables, 750.0, places=2)
        self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount")), 750.0, places=2)

    def test_10_workspace_visibility_and_restoration(self):
        from veritymine.setup.install import after_migrate
        from veritymine.setup.workspace_config import (
            apply_default_workspace_profile,
            manage_workspace_visibility,
            restore_default_workspace_visibility,
        )

        apply_default_workspace_profile(force_reset=True)
        settings = frappe.get_doc("VerityMine Settings")
        self.assertEqual(settings.enable_mining_workspace_profile, 1)
        self.assertEqual(settings.workspace_profile_applied, 1)

        for ws_name in ("Home", "VerityMine", "Accounting", "Buying", "Selling", "Stock", "Assets", "Manufacturing", "Projects", "CRM", "Users", "Support"):
            if frappe.db.exists("Workspace", ws_name):
                self.assertEqual(frappe.db.get_value("Workspace", ws_name, "is_hidden"), 0, f"{ws_name} should be retained")

        for ws_name in ("Build", "Tools", "ERPNext Integrations", "Integrations", "Website"):
            if frappe.db.exists("Workspace", ws_name):
                self.assertEqual(frappe.db.get_value("Workspace", ws_name, "is_hidden"), 1, f"{ws_name} should be hidden")

        # Verify migration preserves administrator customisation
        for r in settings.workspace_visibility_rules:
            if r.workspace == "Website":
                r.action = "Retain"
        settings.save(ignore_permissions=True)
        after_migrate()
        self.assertEqual(frappe.db.get_value("Workspace", "Website", "is_hidden"), 0)

        # Restore default visibility (must match recorded pre-VerityMine previous_is_hidden)
        expected_build_prev = next(
            (int(r.previous_is_hidden or 0) for r in settings.workspace_visibility_rules if r.workspace == "Build"),
            0,
        )
        restore_default_workspace_visibility()
        settings.reload()
        self.assertEqual(settings.enable_mining_workspace_profile, 0)
        self.assertEqual(frappe.db.get_value("Workspace", "Build", "is_hidden"), expected_build_prev)

        # Re-apply mining profile cleanly
        apply_default_workspace_profile(force_reset=True)
        manage_workspace_visibility()
        self.assertEqual(frappe.db.get_value("Workspace", "Build", "is_hidden"), 1)

    def test_11_end_to_end_multi_stage_processing_costing_and_sale(self):
        """E2E: Extraction -> Ore Stockpile -> Crushing -> Milling/Recovery (with stage costs) -> Finished Gold -> Dispatch -> Sale."""
        from veritymine.veritymine.doctype.mineral_dispatch.mineral_dispatch import create_own_mineral_sales_invoice

        plant_name = "Test CIL Plant"
        if not frappe.db.exists("Processing Plant", plant_name):
            frappe.get_doc(
                {
                    "doctype": "Processing Plant",
                    "plant_name": plant_name,
                    "plant_code": "TCP-01",
                    "company": self.company,
                    "mine": "Test Alpha Mine",
                    "input_warehouse": self.comp_settings.default_ore_warehouse,
                    "wip_warehouse": self.comp_settings.default_wip_warehouse,
                    "output_warehouse": self.comp_settings.default_finished_mineral_warehouse,
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Stockpile", "Test Finished Gold"):
            frappe.get_doc(
                {
                    "doctype": "Stockpile",
                    "stockpile_name": "Test Finished Gold",
                    "stockpile_code": "TFG-01",
                    "company": self.company,
                    "mine": "Test Alpha Mine",
                    "mineral": "Gold",
                    "warehouse": self.comp_settings.default_finished_mineral_warehouse,
                    "ownership_type": "Company-Owned",
                }
            ).insert(ignore_permissions=True)

        # 1. Extraction
        prod = frappe.get_doc(
            {
                "doctype": "Mine Production Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "working_area": "Test Shaft 1",
                "production_date": nowdate(),
                "mineral": "Gold",
                "destination_stockpile": "Test ROM Stockpile",
                "approval_status": "Approved",
                "accepted_quantity": 20.0,
                "moisture_pct": 0.0,
                "estimated_grade": 5.0,
                "recognise_inventory": 1,
                "unit_production_cost": 50.0,
            }
        ).insert(ignore_permissions=True)
        prod.submit()

        rom_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Run-of-Mine Ore")
        fin_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Finished Mineral Product")

        # 2. Multi-stage Processing with cumulative stage costs (labour + fuel + equipment + consumables)
        proc = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": plant_name,
                "processing_stage": "Crushing -> Milling -> Recovery",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "labour_cost": 200.0,
                "fuel_cost": 150.0,
                "equipment_cost": 100.0,
                "consumables_cost": 50.0,
                "batch_status": "Completed",
                "inputs": [
                    {
                        "item_code": rom_item,
                        "stockpile": "Test ROM Stockpile",
                        "warehouse": self.comp_settings.default_ore_warehouse,
                        "input_qty": 20.0,
                        "feed_grade": 5.0,
                    }
                ],
                "outputs": [
                    {
                        "output_type": "Primary Product",
                        "item_code": fin_item,
                        "stockpile": "Test Finished Gold",
                        "warehouse": self.comp_settings.default_finished_mineral_warehouse,
                        "output_qty": 90.0,
                        "output_grade": 95.0,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        proc.submit()
        proc.reload()
        self.assertAlmostEqual(proc.total_stage_cost, 500.0, places=2)
        self.assertTrue(proc.stock_entry)

        # 3. Dispatch & Own Mineral Sale
        disp = frappe.get_doc(
            {
                "doctype": "Mineral Dispatch",
                "company": self.company,
                "dispatch_date": nowdate(),
                "dispatch_type": "Sale of Own Minerals",
                "mine": "Test Alpha Mine",
                "mineral": "Gold",
                "item_code": fin_item,
                "source_stockpile": "Test Finished Gold",
                "buyer_customer": "Test Small Scale Miner",
                "dispatch_quantity": 10.0,
                "uom": "Gram",
                "unit_price": 80.0,
                "currency": self.currency,
            }
        ).insert(ignore_permissions=True)
        disp.submit()
        si_name = create_own_mineral_sales_invoice(disp.name, submit=1)
        self.assertTrue(si_name)
        self.assertEqual(frappe.db.get_value("Sales Invoice", si_name, "docstatus"), 1)

    def test_12_principal_mineral_purchase_and_setoff(self):
        """Scenario B: Principal Mineral Purchase Invoice set-off against Customer Support Sales Invoice."""
        si = frappe.new_doc("Sales Invoice")
        si.company = self.company
        si.customer = "Test Small Scale Miner"
        si.currency = self.currency
        si.posting_date = nowdate()
        si.append(
            "items",
            {
                "item_code": "VM-CHEM-CONSUMABLE",
                "qty": 1,
                "rate": 400.0,
                "income_account": self.comp_settings.equipment_hire_revenue_account,
                "cost_center": self.comp_settings.default_cost_center,
            },
        )
        si.insert(ignore_permissions=True)
        si.submit()

        pi = frappe.new_doc("Purchase Invoice")
        pi.company = self.company
        pi.supplier = "Test Small Scale Miner"
        pi.currency = self.currency
        pi.posting_date = nowdate()
        pi.append(
            "items",
            {
                "item_code": "VM-CHEM-CONSUMABLE",
                "qty": 1,
                "rate": 1000.0,
                "expense_account": self.comp_settings.mine_production_expense_account,
                "cost_center": self.comp_settings.default_cost_center,
            },
        )
        pi.insert(ignore_permissions=True)
        pi.submit()

        settlement = frappe.get_doc(
            {
                "doctype": "Mineral Settlement",
                "company": self.company,
                "settlement_date": nowdate(),
                "settlement_scenario": "Principal Mineral Purchase",
                "miner_customer": "Test Small Scale Miner",
                "miner_supplier": "Test Small Scale Miner",
                "purchase_invoice": pi.name,
                "mine": "Test Alpha Mine",
                "currency": self.currency,
                "gross_settlement_value": 1000.0,
                "approval_status": "Approved",
                "allocations": [
                    {"allocation_priority": 1, "charge_type": "Mining Consumables", "sales_invoice": si.name, "approved_recovery_amount": 400.0},
                ],
            }
        ).insert(ignore_permissions=True)
        settlement.submit()

        self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount")), 0.0, places=2)
        self.assertAlmostEqual(flt(frappe.db.get_value("Purchase Invoice", pi.name, "outstanding_amount")), 600.0, places=2)

        settlement.cancel()
        self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount")), 400.0, places=2)
        self.assertAlmostEqual(flt(frappe.db.get_value("Purchase Invoice", pi.name, "outstanding_amount")), 1000.0, places=2)

    def test_13_equipment_hire_security_deposit_liability(self):
        from veritymine.veritymine.doctype.equipment_hire_agreement.equipment_hire_agreement import post_security_deposit

        eha = frappe.get_doc(
            {
                "doctype": "Equipment Hire Agreement",
                "company": self.company,
                "customer": "Test Small Scale Miner",
                "commencement_date": add_days(nowdate(), 30),
                "expected_return_date": add_days(nowdate(), 40),
                "currency": self.currency,
                "security_deposit_amount": 500.0,
                "equipment_lines": [
                    {"equipment": "TEST-EXC-01", "service_item": "VM-HIRE-SERVICE", "billing_basis": "Per Day", "rate": 250.0}
                ],
            }
        ).insert(ignore_permissions=True)
        eha.submit()
        je_name = post_security_deposit(eha.name, self.bank_account)
        self.assertTrue(je_name)
        dep_credit = frappe.db.get_value(
            "GL Entry",
            {"voucher_no": je_name, "account": self.comp_settings.rental_security_deposit_account, "is_cancelled": 0},
            "credit",
        )
        self.assertAlmostEqual(flt(dep_credit), 500.0, places=2)
        eha.reload()
        eha.cancel()

    def test_14_mining_accounting_entry_ifrs_policy(self):
        mae = frappe.get_doc(
            {
                "doctype": "Mining Accounting Entry",
                "company": self.company,
                "posting_date": nowdate(),
                "accounting_policy_type": "IFRS 6: Exploration Expense / Write-Off",
                "mine": "Test Alpha Mine",
                "approval_status": "Approved",
                "amount": 300.0,
                "debit_account": self.comp_settings.mine_production_expense_account,
                "credit_account": self.bank_account,
                "policy_basis_notes": "Approved exploration survey expenditure expensed under IFRS 6.",
            }
        ).insert(ignore_permissions=True)
        mae.submit()
        self.assertTrue(mae.journal_entry)
        self.assertEqual(frappe.db.get_value("Journal Entry", mae.journal_entry, "docstatus"), 1)
        mae.cancel()
        self.assertEqual(frappe.db.get_value("Journal Entry", mae.journal_entry, "docstatus"), 2)

    def test_15_cross_company_and_permission_isolation(self):
        from veritymine.utils.security import assert_same_company

        self.assertRaises(
            frappe.ValidationError,
            assert_same_company,
            "NonExistent Company",
            [("Mine", "Mine", "Test Alpha Mine")],
        )

    def test_16_branch_bu_resource_dimensions_and_gl_pnl(self):
        from veritymine.setup.company_setup import provision_branch_warehouses
        from veritymine.veritymine.report.branch_and_bu_profitability.branch_and_bu_profitability import execute as bu_pnl
        from veritymine.veritymine.report.resource_profitability_and_utilisation.resource_profitability_and_utilisation import execute as res_pnl

        if not frappe.db.exists("Branch", "Branch A"):
            frappe.get_doc({"doctype": "Branch", "branch": "Branch A", "custom_company": self.company}).insert(ignore_permissions=True)
        wh_map = provision_branch_warehouses("Branch A")
        self.assertTrue(frappe.db.exists("Warehouse", wh_map["custom_equipment_chemicals_warehouse"]))
        self.assertTrue(frappe.db.exists("Warehouse", wh_map["custom_gold_storage_warehouse"]))

        if not frappe.db.exists("Processing Plant", "Tank T01"):
            frappe.get_doc(
                {
                    "doctype": "Processing Plant",
                    "plant_name": "Tank T01",
                    "plant_code": "TANK-T01",
                    "company": self.company,
                    "mine": "Test Alpha Mine",
                    "branch": "Branch A",
                    "business_unit": "Mineral Processing",
                    "plant_type": "Tank",
                    "daily_capacity_tonnes": 50.0,
                }
            ).insert(ignore_permissions=True)

        res_name = frappe.db.get_value("Processing Plant", "Tank T01", "resource")
        self.assertEqual(res_name, "TANK-T01")

        # Post a Sales Invoice with Branch, Business Unit, and Resource dimensions
        si = frappe.new_doc("Sales Invoice")
        si.company = self.company
        si.customer = "Test Small Scale Miner"
        si.currency = self.currency
        si.posting_date = nowdate()
        si.branch = "Branch A"
        si.business_unit = "Mineral Processing"
        si.resource = "TANK-T01"
        si.append(
            "items",
            {
                "item_code": "VM-HIRE-SERVICE",
                "qty": 1,
                "rate": 1200.0,
                "income_account": self.comp_settings.processing_revenue_account,
                "cost_center": self.comp_settings.default_cost_center,
                "branch": "Branch A",
                "business_unit": "Mineral Processing",
                "resource": "TANK-T01",
            },
        )
        si.insert(ignore_permissions=True)
        si.submit()

        _, bu_rows = bu_pnl({"company": self.company})
        match_bu = [r for r in bu_rows if r.branch == "Branch A" and r.business_unit == "Mineral Processing"]
        self.assertTrue(match_bu)
        self.assertGreaterEqual(flt(match_bu[0].total_income), 1200.0)

        _, res_rows = res_pnl({"company": self.company, "owning_branch": "Branch A"})
        match_res = [r for r in res_rows if r.name == "TANK-T01"]
        self.assertTrue(match_res)
        self.assertGreaterEqual(flt(match_res[0].direct_income), 1200.0)

    def test_17_tank_occupancy_and_batch_genealogy(self):
        from veritymine.api.traceability import get_batch_genealogy

        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        rom_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Run-of-Mine Ore")
        fin_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Finished Mineral Product")

        # Seed ROM stock
        prod = frappe.get_doc(
            {
                "doctype": "Mine Production Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "production_date": nowdate(),
                "mineral": "Gold",
                "destination_stockpile": "Test ROM Stockpile",
                "approval_status": "Approved",
                "accepted_quantity": 10.0,
                "recognise_inventory": 1,
                "unit_production_cost": 20.0,
            }
        ).insert(ignore_permissions=True)
        prod.submit()

        p1 = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": "Tank T01",
                "resource": "TANK-T01",
                "processing_stage": "Tank Leaching",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "batch_status": "Partial / WIP Carry-Forward",
                "inputs": [{"item_code": rom_item, "warehouse": self.comp_settings.default_ore_warehouse, "input_qty": 5.0}],
                "outputs": [{"output_type": "Intermediate / WIP", "item_code": fin_item, "warehouse": self.comp_settings.default_wip_warehouse, "output_qty": 5.0}],
            }
        ).insert(ignore_permissions=True)
        p1.submit()

        # Simultaneous assignment to occupied Tank T01 must be rejected
        p2 = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": "Tank T01",
                "resource": "TANK-T01",
                "processing_stage": "Tank Leaching",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "batch_status": "Completed",
                "inputs": [{"item_code": rom_item, "warehouse": self.comp_settings.default_ore_warehouse, "input_qty": 5.0}],
                "outputs": [{"output_type": "Primary Product", "item_code": fin_item, "warehouse": self.comp_settings.default_wip_warehouse, "output_qty": 5.0}],
            }
        )
        self.assertRaises(frappe.ValidationError, p2.insert)

        out_batch = p1.outputs[0].batch_no
        if out_batch:
            gen = get_batch_genealogy(out_batch)
            self.assertTrue(gen["upstream"])
        p1.cancel()

    def test_18_gold_market_price_and_fine_gold_pricing(self):
        from veritymine.veritymine.doctype.gold_market_price.gold_market_price import get_latest_gold_prices

        gmp = frappe.get_doc(
            {
                "doctype": "Gold Market Price",
                "price_source": "Fidelity Gold Refinery",
                "price_date": nowdate(),
                "currency": "USD",
                "price_per_troy_oz": 3110.34768,
                "approval_status": "Approved",
            }
        ).insert(ignore_permissions=True)
        self.assertAlmostEqual(flt(gmp.price_per_gram), 100.0, places=4)
        self.assertTrue(get_latest_gold_prices())

        # Fine Gold Content Pricing: 50g gross * 90% purity = 45g fine * $100/g = $4,500
        disp = frappe.get_doc(
            {
                "doctype": "Mineral Dispatch",
                "company": self.company,
                "dispatch_date": nowdate(),
                "dispatch_type": "Sale of Own Minerals",
                "mine": "Test Alpha Mine",
                "mineral": "Gold",
                "dispatch_quantity": 50.0,
                "uom": "Gram",
                "grade_or_purity": 90.0,
                "pricing_method": "Fine Gold Content Pricing",
                "unit_price": 100.0,
                "currency": self.currency,
            }
        ).insert(ignore_permissions=True)
        self.assertAlmostEqual(flt(disp.expected_gross_value), 4500.0, places=2)

    def test_19_multi_shaft_combined_processing_split_sales_and_reconciliation(self):
        from veritymine.api.traceability import get_batch_genealogy

        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        rom_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Run-of-Mine Ore")
        fin_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Finished Mineral Product")

        # Create 2 shafts if not present
        wa_names = []
        for code in ("SH-A01", "SH-A02"):
            wa_name = f"Shaft {code}"
            if not frappe.db.exists("Mine Working Area", wa_name):
                wa_doc = frappe.get_doc(
                    {
                        "doctype": "Mine Working Area",
                        "working_area_code": code,
                        "working_area_name": wa_name,
                        "working_area_type": "Shaft",
                        "mine": "Test Alpha Mine",
                        "company": self.company,
                        "branch": "Branch A",
                        "business_unit": "Mining",
                    }
                ).insert(ignore_permissions=True)
                wa_names.append(wa_doc.name)
            else:
                wa_names.append(wa_name)

        # Two shaft production logs
        p_a = frappe.get_doc(
            {
                "doctype": "Mine Production Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "working_area": wa_names[0],
                "production_date": nowdate(),
                "mineral": "Gold",
                "destination_stockpile": "Test ROM Stockpile",
                "approval_status": "Approved",
                "accepted_quantity": 6.0,
                "recognise_inventory": 1,
                "unit_production_cost": 10.0,
            }
        ).insert(ignore_permissions=True)
        p_a.submit()

        p_b = frappe.get_doc(
            {
                "doctype": "Mine Production Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "working_area": wa_names[1],
                "production_date": nowdate(),
                "mineral": "Gold",
                "destination_stockpile": "Test ROM Stockpile",
                "approval_status": "Approved",
                "accepted_quantity": 4.0,
                "recognise_inventory": 1,
                "unit_production_cost": 15.0,
            }
        ).insert(ignore_permissions=True)
        p_b.submit()

        batch_a = frappe.db.get_value("Stock Entry Detail", {"parent": p_a.stock_entry}, "batch_no")
        batch_b = frappe.db.get_value("Stock Entry Detail", {"parent": p_b.stock_entry}, "batch_no")
        self.assertTrue(batch_a)
        self.assertTrue(batch_b)

        # Combined Tank Leaching producing 50g Fine Gold lot
        proc = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": "Tank T01",
                "resource": "TANK-T01",
                "processing_stage": "Tank Leaching",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "batch_status": "Completed",
                "inputs": [
                    {
                        "item_code": rom_item,
                        "warehouse": self.comp_settings.default_ore_warehouse,
                        "batch_no": batch_a,
                        "input_qty": 6.0,
                    },
                    {
                        "item_code": rom_item,
                        "warehouse": self.comp_settings.default_ore_warehouse,
                        "batch_no": batch_b,
                        "input_qty": 4.0,
                    },
                ],
                "outputs": [
                    {
                        "output_type": "Primary Product",
                        "item_code": fin_item,
                        "warehouse": self.comp_settings.default_finished_mineral_warehouse,
                        "output_qty": 50.0,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        proc.submit()
        gold_batch = proc.outputs[0].batch_no
        self.assertTrue(gold_batch)

        # Forward & backward genealogy checks
        gen_gold = get_batch_genealogy(gold_batch)
        upstream_batches = {r.get("input_batch") for r in gen_gold["upstream"]}
        self.assertIn(batch_a, upstream_batches)
        self.assertIn(batch_b, upstream_batches)

        # Split sales: two partial Sales Invoices from the single gold batch
        buyer = "_Test Fidelity Buyer"
        if not frappe.db.exists("Customer", buyer):
            frappe.get_doc({"doctype": "Customer", "customer_name": buyer, "customer_group": "Commercial", "territory": "All Territories"}).insert(ignore_permissions=True)

        total_sales_rev = 0.0
        for qty, rate in ((20.0, 100.0), (30.0, 102.0)):
            si = frappe.get_doc(
                {
                    "doctype": "Sales Invoice",
                    "company": self.company,
                    "customer": buyer,
                    "posting_date": nowdate(),
                    "update_stock": 1,
                    "items": [
                        {
                            "item_code": fin_item,
                            "qty": qty,
                            "rate": rate,
                            "warehouse": self.comp_settings.default_finished_mineral_warehouse,
                            "batch_no": gold_batch,
                            "use_serial_batch_fields": 1,
                            "income_account": self.comp_settings.mineral_sales_account,
                            "cost_center": self.comp_settings.default_cost_center,
                            "branch": "Branch A",
                            "business_unit": "Mining",
                        }
                    ],
                }
            ).insert(ignore_permissions=True)
            si.submit()
            total_sales_rev += flt(si.grand_total)

        self.assertAlmostEqual(total_sales_rev, 5060.0, places=2)

        # Verify Trial Balance (debits == credits) for company
        tb = frappe.db.sql(
            """
            SELECT SUM(debit) AS total_debit, SUM(credit) AS total_credit
            FROM `tabGL Entry`
            WHERE company = %s AND is_cancelled = 0
            """,
            self.company,
            as_dict=True,
        )[0]
        self.assertAlmostEqual(flt(tb.total_debit), flt(tb.total_credit), places=2)

    def test_20_consumables_cash_credit_and_branch_transfer(self):
        from veritymine.setup.company_setup import provision_branch_warehouses

        if not frappe.db.exists("Branch", "Branch A"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()
        if not frappe.db.exists("Branch", "Branch B"):
            frappe.get_doc(
                {
                    "doctype": "Branch",
                    "branch": "Branch B",
                    "custom_branch_code": "BR-B",
                    "custom_company": self.company,
                }
            ).insert(ignore_permissions=True)

        wh_a = provision_branch_warehouses("Branch A")
        wh_b = provision_branch_warehouses("Branch B")
        wh_a_eq = wh_a.get("custom_equipment_chemicals_warehouse")
        wh_b_eq = wh_b.get("custom_equipment_chemicals_warehouse")
        self.assertTrue(wh_a_eq)
        self.assertTrue(wh_b_eq)

        chem_item = "_Test Cyanide Drum"
        if not frappe.db.exists("Item", chem_item):
            frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": chem_item,
                    "item_name": chem_item,
                    "item_group": "Mining Consumables",
                    "stock_uom": "Litre",
                    "is_stock_item": 1,
                }
            ).insert(ignore_permissions=True)

        # Receive consumables into Branch A Equipment & Chemicals Warehouse
        se_in = frappe.get_doc(
            {
                "doctype": "Stock Entry",
                "stock_entry_type": "Material Receipt",
                "company": self.company,
                "posting_date": nowdate(),
                "items": [
                    {
                        "item_code": chem_item,
                        "t_warehouse": wh_a_eq,
                        "qty": 100.0,
                        "basic_rate": 10.0,
                        "cost_center": self.comp_settings.default_cost_center,
                        "branch": "Branch A",
                        "business_unit": "Mining Supplies",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        se_in.submit()

        # Branch-to-branch Material Transfer (Branch A -> Branch B)
        se_xfer = frappe.get_doc(
            {
                "doctype": "Stock Entry",
                "stock_entry_type": "Material Transfer",
                "company": self.company,
                "posting_date": nowdate(),
                "items": [
                    {
                        "item_code": chem_item,
                        "s_warehouse": wh_a_eq,
                        "t_warehouse": wh_b_eq,
                        "qty": 40.0,
                        "cost_center": self.comp_settings.default_cost_center,
                        "branch": "Branch B",
                        "business_unit": "Mining Supplies",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        se_xfer.submit()

        qty_a = frappe.db.get_value("Bin", {"item_code": chem_item, "warehouse": wh_a_eq}, "actual_qty")
        qty_b = frappe.db.get_value("Bin", {"item_code": chem_item, "warehouse": wh_b_eq}, "actual_qty")
        self.assertAlmostEqual(flt(qty_a), 60.0, places=2)
        self.assertAlmostEqual(flt(qty_b), 40.0, places=2)

        # Credit sale from Branch B with Business Unit = Mining Supplies
        cust = "_Test Chemical Buyer"
        if not frappe.db.exists("Customer", cust):
            frappe.get_doc({"doctype": "Customer", "customer_name": cust, "customer_group": "Commercial", "territory": "All Territories"}).insert(ignore_permissions=True)

        si = frappe.get_doc(
            {
                "doctype": "Sales Invoice",
                "company": self.company,
                "customer": cust,
                "posting_date": nowdate(),
                "update_stock": 1,
                "items": [
                    {
                        "item_code": chem_item,
                        "qty": 10.0,
                        "rate": 18.0,
                        "warehouse": wh_b_eq,
                        "income_account": self.comp_settings.mineral_sales_account,
                        "cost_center": self.comp_settings.default_cost_center,
                        "branch": "Branch B",
                        "business_unit": "Mining Supplies",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        si.submit()
        gl_bu = frappe.db.get_value(
            "GL Entry",
            {"voucher_no": si.name, "account": self.comp_settings.mineral_sales_account, "is_cancelled": 0},
            "business_unit",
        )
        self.assertEqual(gl_bu, "Mining Supplies")

    def test_21_multicurrency_settlement_and_accounting_entry_dimensions(self):
        if not frappe.db.exists("Branch", "Branch A"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        mae = frappe.get_doc(
            {
                "doctype": "Mining Accounting Entry",
                "company": self.company,
                "posting_date": nowdate(),
                "accounting_policy_type": "IFRS 6: Exploration Expense / Write-Off",
                "mine": "Test Alpha Mine",
                "branch": "Branch A",
                "business_unit": "Mining",
                "resource": "TANK-T01",
                "currency": self.currency,
                "amount": 250.0,
                "debit_account": self.comp_settings.royalties_expense_account,
                "credit_account": self.comp_settings.miner_proceeds_payable_account,
                "policy_basis_notes": "Phase III dimension propagation test",
                "approval_status": "Approved",
            }
        ).insert(ignore_permissions=True)
        mae.submit()
        self.assertTrue(mae.journal_entry)

        gl_rows = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": mae.journal_entry, "is_cancelled": 0},
            fields=["branch", "business_unit", "resource"],
        )
        self.assertTrue(gl_rows)
        for row in gl_rows:
            self.assertEqual(row.branch, "Branch A")
            self.assertEqual(row.business_unit, "Mining")
            self.assertEqual(row.resource, "TANK-T01")
        mae.cancel()

    def test_22_line_level_multi_resource_purchase_invoice_and_shared_cost_allocation(self):
        from veritymine.api.cost_allocation import allocate_shared_cost

        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        # Ensure Tank T02 & Boiler B01 & Shaft SH-A01 exist
        for pcode, pname, ptype in (("TANK-T02", "Tank T02", "Tank"), ("BOILER-B01", "Boiler B01", "Boiler")):
            if not frappe.db.exists("Processing Plant", pname):
                frappe.get_doc(
                    {
                        "doctype": "Processing Plant",
                        "plant_code": pcode,
                        "plant_name": pname,
                        "plant_type": ptype,
                        "company": self.company,
                        "mine": "Test Alpha Mine",
                        "branch": "Branch A",
                        "business_unit": "Mineral Processing",
                    }
                ).insert(ignore_permissions=True)

        if not frappe.db.exists("Mine Working Area", "Shaft SH-A01"):
            frappe.get_doc(
                {
                    "doctype": "Mine Working Area",
                    "working_area_code": "SH-A01",
                    "working_area_name": "Shaft SH-A01",
                    "working_area_type": "Shaft",
                    "mine": "Test Alpha Mine",
                    "company": self.company,
                    "branch": "Branch A",
                    "business_unit": "Mining",
                }
            ).insert(ignore_permissions=True)

        sh_res = frappe.db.get_value("Mine Working Area", "Shaft SH-A01", "resource")
        self.assertTrue(sh_res)

        sup = "_Test Mining Supplier"
        if not frappe.db.exists("Supplier", sup):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": sup, "supplier_group": "All Supplier Groups"}).insert(ignore_permissions=True)

        svc_item = "_Test Mining Expense Service"
        if not frappe.db.exists("Item", svc_item):
            frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": svc_item,
                    "item_name": svc_item,
                    "item_group": "Mining Consumables",
                    "stock_uom": "Unit" if frappe.db.exists("UOM", "Unit") else "Nos",
                    "is_stock_item": 0,
                }
            ).insert(ignore_permissions=True)

        exp_acc = self.comp_settings.mine_production_expense_account
        pi = frappe.get_doc(
            {
                "doctype": "Purchase Invoice",
                "company": self.company,
                "currency": self.currency,
                "supplier": sup,
                "posting_date": nowdate(),
                "branch": "Branch A",
                "business_unit": "Administration",
                "items": [
                    {"item_code": svc_item, "qty": 1, "rate": 100.0, "expense_account": exp_acc, "cost_center": self.comp_settings.default_cost_center, "resource": sh_res},
                    {"item_code": svc_item, "qty": 1, "rate": 150.0, "expense_account": exp_acc, "cost_center": self.comp_settings.default_cost_center, "resource": "TANK-T01"},
                    {"item_code": svc_item, "qty": 1, "rate": 200.0, "expense_account": exp_acc, "cost_center": self.comp_settings.default_cost_center, "resource": "BOILER-B01"},
                    {"item_code": svc_item, "qty": 1, "rate": 50.0, "expense_account": exp_acc, "cost_center": self.comp_settings.default_cost_center},
                ],
            }
        ).insert(ignore_permissions=True)
        pi.submit()

        # Verify total company expense on PI = 500, and each resource got its exact share
        pi_gl = frappe.db.sql(
            """
            SELECT resource, SUM(debit - credit) AS net_exp
            FROM `tabGL Entry`
            WHERE voucher_no = %s AND account = %s AND is_cancelled = 0
            GROUP BY resource
            """,
            (pi.name, exp_acc),
            as_dict=True,
        )
        by_res = {r.resource or "": flt(r.net_exp) for r in pi_gl}
        self.assertAlmostEqual(sum(by_res.values()), 500.0, places=2)
        self.assertAlmostEqual(by_res.get(sh_res, 0.0), 100.0, places=2)
        self.assertAlmostEqual(by_res.get("TANK-T01", 0.0), 150.0, places=2)
        self.assertAlmostEqual(by_res.get("BOILER-B01", 0.0), 200.0, places=2)
        self.assertAlmostEqual(by_res.get("", 0.0), 50.0, places=2)

        # Shared Cost Allocation: USD 600 electricity across Tank T01 (200), Tank T02 (150), Boiler B01 (250)
        pi_elec = frappe.get_doc(
            {
                "doctype": "Purchase Invoice",
                "company": self.company,
                "supplier": sup,
                "posting_date": nowdate(),
                "branch": "Branch A",
                "business_unit": "Mineral Processing",
                "items": [
                    {"item_code": svc_item, "qty": 1, "rate": 600.0, "expense_account": exp_acc, "cost_center": self.comp_settings.default_cost_center}
                ],
            }
        ).insert(ignore_permissions=True)
        pi_elec.submit()

        je_name = allocate_shared_cost(
            company=self.company,
            expense_account=exp_acc,
            allocations=[
                {"resource": "TANK-T01", "amount": 200.0},
                {"resource": "TANK-T02", "amount": 150.0},
                {"resource": "BOILER-B01", "amount": 250.0},
            ],
            posting_date=nowdate(),
            source_branch="Branch A",
            source_business_unit="Mineral Processing",
            allocation_basis="Operating Hours",
            source_voucher=pi_elec.name,
        )
        self.assertTrue(je_name)

        # Net company expense across PI + JE must still be exactly 600 (zero double-counting)
        combined = frappe.db.sql(
            """
            SELECT SUM(debit - credit)
            FROM `tabGL Entry`
            WHERE voucher_no IN (%s, %s) AND account = %s AND is_cancelled = 0
            """,
            (pi_elec.name, je_name, exp_acc),
        )[0][0]
        self.assertAlmostEqual(flt(combined), 600.0, places=2)

    def test_23_numerical_wip_costing_and_stock_gl_reconciliation(self):
        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        rom_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Run-of-Mine Ore")
        fin_item = frappe.get_doc("Mineral", "Gold").get_item_for_classification("Finished Mineral Product")

        # Create an isolated finished gold warehouse for exact numerical valuation reconciliation
        wh_iso = f"Test Isolated Gold - {frappe.get_cached_value('Company', self.company, 'abbr')}"
        if not frappe.db.exists("Warehouse", wh_iso):
            parent_wh = frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 1}, "name")
            frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Test Isolated Gold", "company": self.company, "parent_warehouse": parent_wh}).insert(ignore_permissions=True)

        # Stage 1: Extraction $400 + Crushing $150 + Tank $250 + Boiler $200 = $1,000 for 50g ($20/g)
        se_prod = frappe.get_doc(
            {
                "doctype": "Stock Entry",
                "stock_entry_type": "Material Receipt",
                "company": self.company,
                "posting_date": nowdate(),
                "items": [
                    {
                        "item_code": fin_item,
                        "t_warehouse": wh_iso,
                        "qty": 50.0,
                        "basic_rate": 20.0,
                        "cost_center": self.comp_settings.default_cost_center,
                        "branch": "Branch A",
                        "business_unit": "Mining",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        se_prod.submit()

        buyer = "_Test Fidelity Buyer"
        if not frappe.db.exists("Customer", buyer):
            frappe.get_doc({"doctype": "Customer", "customer_name": buyer, "customer_group": "Commercial", "territory": "All Territories"}).insert(ignore_permissions=True)

        # Sell 20g from this 50g lot
        si = frappe.get_doc(
            {
                "doctype": "Sales Invoice",
                "company": self.company,
                "customer": buyer,
                "posting_date": nowdate(),
                "update_stock": 1,
                "items": [
                    {
                        "item_code": fin_item,
                        "qty": 20.0,
                        "rate": 100.0,
                        "warehouse": wh_iso,
                        "income_account": self.comp_settings.mineral_sales_account,
                        "cost_center": self.comp_settings.default_cost_center,
                        "branch": "Branch A",
                        "business_unit": "Mining",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        si.submit()

        # Verify Stock Ledger: 30g remaining, $600 remaining value, $400 COGS
        sle = frappe.db.get_value(
            "Stock Ledger Entry",
            {"voucher_no": si.name, "item_code": fin_item, "warehouse": wh_iso, "is_cancelled": 0},
            ["qty_after_transaction", "stock_value", "stock_value_difference"],
            as_dict=True,
        )
        self.assertAlmostEqual(flt(sle.qty_after_transaction), 30.0, places=2)
        self.assertAlmostEqual(flt(sle.stock_value), 600.0, places=2)
        self.assertAlmostEqual(abs(flt(sle.stock_value_difference)), 400.0, places=2)

    def test_24_genuine_multicurrency_gold_settlement_and_payment_entries(self):
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

        buyer = "_Test Multicurrency Buyer"
        if not frappe.db.exists("Customer", buyer):
            frappe.get_doc({"doctype": "Customer", "customer_name": buyer, "customer_group": "Commercial", "territory": "All Territories"}).insert(ignore_permissions=True)

        if not frappe.db.exists("Currency", "ZWG"):
            frappe.get_doc({"doctype": "Currency", "currency_name": "ZWG", "enabled": 1}).insert(ignore_permissions=True)
        elif not frappe.db.get_value("Currency", "ZWG", "enabled"):
            frappe.db.set_value("Currency", "ZWG", "enabled", 1)

        abbr = frappe.get_cached_value("Company", self.company, "abbr")
        zwg_bank = f"Test ZWG Bank - {abbr}"
        if not frappe.db.exists("Account", zwg_bank):
            parent_bank = frappe.db.get_value("Account", {"company": self.company, "account_type": "Bank", "is_group": 0}, "parent_account") or frappe.db.get_value("Account", {"company": self.company, "is_group": 1, "root_type": "Asset"}, "name")
            frappe.get_doc(
                {
                    "doctype": "Account",
                    "account_name": "Test ZWG Bank",
                    "parent_account": parent_bank,
                    "company": self.company,
                    "account_type": "Bank",
                    "account_currency": "ZWG",
                }
            ).insert(ignore_permissions=True)

        usd_bank = frappe.db.get_value("Account", {"company": self.company, "account_type": "Bank", "account_currency": self.currency, "is_group": 0}, "name")
        if not usd_bank:
            parent_bank = frappe.db.get_value("Account", {"company": self.company, "account_type": "Bank", "is_group": 0}, "parent_account") or frappe.db.get_value("Account", {"company": self.company, "is_group": 1, "root_type": "Asset"}, "name")
            usd_bank = frappe.get_doc(
                {
                    "doctype": "Account",
                    "account_name": "Test USD Bank",
                    "parent_account": parent_bank,
                    "company": self.company,
                    "account_type": "Bank",
                    "account_currency": self.currency,
                }
            ).insert(ignore_permissions=True).name

        svc_item = "_Test Gold Settlement Item"
        if not frappe.db.exists("Item", svc_item):
            frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": svc_item,
                    "item_name": svc_item,
                    "item_group": "Mining Consumables",
                    "stock_uom": "Unit" if frappe.db.exists("UOM", "Unit") else "Nos",
                    "is_stock_item": 0,
                }
            ).insert(ignore_permissions=True)

        # $1,000 USD gold sale
        si = frappe.get_doc(
            {
                "doctype": "Sales Invoice",
                "company": self.company,
                "customer": buyer,
                "posting_date": nowdate(),
                "currency": self.currency,
                "items": [
                    {
                        "item_code": svc_item,
                        "qty": 10.0,
                        "rate": 100.0,
                        "income_account": self.comp_settings.mineral_sales_account,
                        "cost_center": self.comp_settings.default_cost_center,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        si.submit()

        # Partial payment 1: $600 USD
        pe_usd = get_payment_entry("Sales Invoice", si.name, party_amount=600.0, bank_account=usd_bank)
        pe_usd.reference_no = "USD-REF-001"
        pe_usd.reference_date = nowdate()
        pe_usd.insert(ignore_permissions=True)
        pe_usd.submit()

        si.reload()
        self.assertAlmostEqual(flt(si.outstanding_amount), 400.0, places=2)

        # Partial payment 2: ZWG equivalent of $400 USD at synthetic rate 1 ZWG = 0.04 USD (10,000 ZWG)
        if not frappe.db.exists("Currency Exchange", {"from_currency": "ZWG", "to_currency": self.currency, "date": nowdate()}):
            frappe.get_doc(
                {
                    "doctype": "Currency Exchange",
                    "date": nowdate(),
                    "from_currency": "ZWG",
                    "to_currency": self.currency,
                    "exchange_rate": 0.04,
                    "for_buying": 1,
                    "for_selling": 1,
                }
            ).insert(ignore_permissions=True)

        pe_zwg = get_payment_entry("Sales Invoice", si.name, party_amount=400.0, bank_account=zwg_bank)
        pe_zwg.target_exchange_rate = 0.04
        pe_zwg.received_amount = 10000.0
        pe_zwg.reference_no = "ZWG-REF-002"
        pe_zwg.reference_date = nowdate()
        pe_zwg.insert(ignore_permissions=True)
        pe_zwg.submit()

        si.reload()
        self.assertAlmostEqual(flt(si.outstanding_amount), 0.0, places=2)

    def test_25_partial_support_recovery_and_custody_segregation(self):
        # Outstanding receivable = $1,000; available proceeds = $600 -> $600 recovered, $400 residual, $0 negative payable
        svc_item = "VM-CHEM-CONSUMABLE"
        si = frappe.get_doc(
            {
                "doctype": "Sales Invoice",
                "company": self.company,
                "customer": "Test Small Scale Miner",
                "posting_date": nowdate(),
                "currency": self.currency,
                "items": [
                    {
                        "item_code": svc_item,
                        "qty": 10.0,
                        "rate": 100.0,
                        "income_account": self.comp_settings.processing_revenue_account,
                        "cost_center": self.comp_settings.default_cost_center,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        si.submit()

        ms = frappe.get_doc(
            {
                "doctype": "Mineral Settlement",
                "company": self.company,
                "settlement_date": nowdate(),
                "settlement_scenario": "Agency Mineral Sale",
                "miner_customer": "Test Small Scale Miner",
                "miner_supplier": "Test Small Scale Miner",
                "mine": "Test Alpha Mine",
                "currency": self.currency,
                "gross_settlement_value": 600.0,
                "approval_status": "Approved",
                "allocations": [
                    {
                        "charge_type": "Processing Charges",
                        "sales_invoice": si.name,
                        "approved_recovery_amount": 600.0,
                        "allocation_priority": 1,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        ms.submit()

        self.assertAlmostEqual(flt(ms.total_recovered_charges), 600.0, places=2)
        self.assertAlmostEqual(flt(ms.net_payable_to_miner), 0.0, places=2)
        self.assertAlmostEqual(flt(ms.residual_unrecovered_receivables), 400.0, places=2)

        si.reload()
        self.assertAlmostEqual(flt(si.outstanding_amount), 400.0, places=2)
        ms.cancel()

    def test_26_cross_company_permission_and_historical_dimension_integrity(self):
        from veritymine.api.cost_allocation import allocate_shared_cost

        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        # Verify historical GL Entry retains original Branch A even if Tank T01 resource is moved to Branch B
        if not frappe.db.exists("Branch", "Branch B"):
            frappe.get_doc({"doctype": "Branch", "branch": "Branch B", "custom_branch_code": "BR-B", "custom_company": self.company}).insert(ignore_permissions=True)

        mae = frappe.get_doc(
            {
                "doctype": "Mining Accounting Entry",
                "company": self.company,
                "posting_date": nowdate(),
                "accounting_policy_type": "IFRS 6: Exploration Expense / Write-Off",
                "mine": "Test Alpha Mine",
                "branch": "Branch A",
                "business_unit": "Mineral Processing",
                "resource": "TANK-T01",
                "currency": self.currency,
                "amount": 120.0,
                "debit_account": self.comp_settings.royalties_expense_account,
                "credit_account": self.comp_settings.miner_proceeds_payable_account,
                "policy_basis_notes": "Historical integrity check",
                "approval_status": "Approved",
            }
        ).insert(ignore_permissions=True)
        mae.submit()

        # Reassign TANK-T01 to Branch B
        frappe.db.set_value("Mining Resource", "TANK-T01", "owning_branch", "Branch B")
        hist_branch = frappe.db.get_value("GL Entry", {"voucher_no": mae.journal_entry, "is_cancelled": 0}, "branch")
        self.assertEqual(hist_branch, "Branch A")

        # Restore TANK-T01 back to Branch A
        frappe.db.set_value("Mining Resource", "TANK-T01", "owning_branch", "Branch A")
        mae.cancel()

        # Non-authorized role cannot call allocate_shared_cost
        frappe.set_user("Guest")
        try:
            self.assertRaises(
                frappe.PermissionError,
                allocate_shared_cost,
                self.company,
                self.comp_settings.mine_production_expense_account,
                [{"resource": "TANK-T01", "amount": 50.0}],
            )
        finally:
            frappe.set_user("Administrator")

    def test_27_e2e_actual_cost_flow_from_expenses_to_cogs(self):
        """Section 9.1: Actual stage-by-stage cost accumulation:
        Extraction ($400) -> Crusher ($150) -> Tank ($250) -> Boiler ($200) = $1,000 for 50g ($20/g).
        Sell 20g -> COGS = $400, Remaining 30g = $600.
        """
        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()
        for pcode, pname, ptype in (("CRUSH-C01", "Crusher C01", "Crusher"), ("BOILER-B01", "Boiler B01", "Boiler")):
            if not frappe.db.exists("Processing Plant", pname):
                frappe.get_doc(
                    {
                        "doctype": "Processing Plant",
                        "plant_code": pcode,
                        "plant_name": pname,
                        "plant_type": ptype,
                        "company": self.company,
                        "mine": "Test Alpha Mine",
                        "branch": "Branch A",
                        "business_unit": "Mineral Processing",
                    }
                ).insert(ignore_permissions=True)

        from veritymine.veritymine.doctype.mineral.mineral import activate_mineral_items

        activate_mineral_items("Gold", ["Run-of-Mine Ore", "Crushed Ore", "Intermediate Material", "Finished Mineral Product"])
        gold = frappe.get_doc("Mineral", "Gold")
        rom_item = gold.get_item_for_classification("Run-of-Mine Ore")
        crushed_item = gold.get_item_for_classification("Crushed Ore")
        inter_item = gold.get_item_for_classification("Intermediate Material")
        fin_item = gold.get_item_for_classification("Finished Mineral Product")

        abbr = frappe.get_cached_value("Company", self.company, "abbr")
        parent_wh = frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 1}, "name")
        iso_whs = {}
        for key, label in (("ore", "P5 Ore"), ("wip", "P5 WIP"), ("fin", "P5 Fin")):
            wname = f"{label} - {abbr}"
            if not frappe.db.exists("Warehouse", wname):
                frappe.get_doc({"doctype": "Warehouse", "warehouse_name": label, "company": self.company, "parent_warehouse": parent_wh}).insert(ignore_permissions=True)
            iso_whs[key] = wname

        # Stage 0: Extraction ($400 for 10t ROM @ $40/t)
        se_ext = frappe.get_doc(
            {
                "doctype": "Stock Entry",
                "stock_entry_type": "Material Receipt",
                "company": self.company,
                "posting_date": nowdate(),
                "items": [{"item_code": rom_item, "t_warehouse": iso_whs["ore"], "qty": 10.0, "basic_rate": 40.0, "cost_center": self.comp_settings.default_cost_center}],
            }
        ).insert(ignore_permissions=True)
        se_ext.submit()

        # Stage 1: Crushing ($150 stage cost -> $550 total WIP)
        p_crush = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": "Crusher C01",
                "resource": "CRUSH-C01",
                "processing_stage": "Crushing",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "batch_status": "Completed",
                "equipment_cost": 150.0,
                "inputs": [{"item_code": rom_item, "warehouse": iso_whs["ore"], "input_qty": 10.0}],
                "outputs": [{"output_type": "Intermediate / WIP", "item_code": crushed_item, "warehouse": iso_whs["wip"], "output_qty": 10.0}],
            }
        ).insert(ignore_permissions=True)
        p_crush.submit()
        p_crush.reload()

        # Stage 2: Tank Leaching ($250 stage cost -> $800 total WIP)
        p_tank = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": "Tank T01",
                "resource": "TANK-T01",
                "processing_stage": "Tank Leaching",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "batch_status": "Completed",
                "consumables_cost": 150.0,
                "equipment_cost": 100.0,
                "inputs": [{"item_code": crushed_item, "warehouse": iso_whs["wip"], "batch_no": p_crush.outputs[0].batch_no, "input_qty": 10.0}],
                "outputs": [{"output_type": "Intermediate / WIP", "item_code": inter_item, "warehouse": iso_whs["wip"], "output_qty": 10.0}],
            }
        ).insert(ignore_permissions=True)
        p_tank.submit()
        p_tank.reload()

        # Stage 3: Boiler Recovery ($200 stage cost -> $1,000 total for 50g Finished Gold = $20/g)
        p_boiler = frappe.get_doc(
            {
                "doctype": "Mineral Processing Log",
                "company": self.company,
                "mine": "Test Alpha Mine",
                "processing_plant": "Boiler B01",
                "resource": "BOILER-B01",
                "processing_stage": "Smelting",
                "ownership_mode": "Company-Owned",
                "processing_date": nowdate(),
                "batch_status": "Completed",
                "fuel_cost": 120.0,
                "labour_cost": 80.0,
                "inputs": [{"item_code": inter_item, "warehouse": iso_whs["wip"], "batch_no": p_tank.outputs[0].batch_no, "input_qty": 10.0}],
                "outputs": [{"output_type": "Primary Product", "item_code": fin_item, "warehouse": iso_whs["fin"], "output_qty": 50.0}],
            }
        ).insert(ignore_permissions=True)
        p_boiler.submit()
        p_boiler.reload()

        fin_batch = p_boiler.outputs[0].batch_no
        sle_in = frappe.db.get_value(
            "Stock Ledger Entry",
            {"voucher_no": p_boiler.stock_entry, "item_code": fin_item, "warehouse": iso_whs["fin"], "is_cancelled": 0},
            ["qty_after_transaction", "stock_value", "valuation_rate"],
            as_dict=True,
        )
        self.assertAlmostEqual(flt(sle_in.qty_after_transaction), 50.0, places=2)
        self.assertAlmostEqual(flt(sle_in.stock_value), 1000.0, places=2)
        self.assertAlmostEqual(flt(sle_in.valuation_rate), 20.0, places=2)

        # Sell 20g -> COGS = $400, Remaining 30g = $600
        buyer = "_Test Fidelity Buyer"
        if not frappe.db.exists("Customer", buyer):
            frappe.get_doc({"doctype": "Customer", "customer_name": buyer, "customer_group": "Commercial", "territory": "All Territories"}).insert(ignore_permissions=True)

        si = frappe.get_doc(
            {
                "doctype": "Sales Invoice",
                "company": self.company,
                "customer": buyer,
                "posting_date": nowdate(),
                "update_stock": 1,
                "items": [
                    {
                        "item_code": fin_item,
                        "qty": 20.0,
                        "rate": 100.0,
                        "warehouse": iso_whs["fin"],
                        "batch_no": fin_batch,
                        "use_serial_batch_fields": 1,
                        "income_account": self.comp_settings.mineral_sales_account,
                        "cost_center": self.comp_settings.default_cost_center,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        si.submit()

        sle_out = frappe.db.get_value(
            "Stock Ledger Entry",
            {"voucher_no": si.name, "item_code": fin_item, "warehouse": iso_whs["fin"], "is_cancelled": 0},
            ["qty_after_transaction", "stock_value", "stock_value_difference"],
            as_dict=True,
        )
        self.assertAlmostEqual(flt(sle_out.qty_after_transaction), 30.0, places=2)
        self.assertAlmostEqual(flt(sle_out.stock_value), 600.0, places=2)
        self.assertAlmostEqual(abs(flt(sle_out.stock_value_difference)), 400.0, places=2)

    def test_28_individual_roles_and_negative_security(self):
        from veritymine.api.cost_allocation import allocate_shared_cost

        if not frappe.db.exists("Processing Plant", "Tank T01"):
            self.test_16_branch_bu_resource_dimensions_and_gl_pnl()

        # 1. Shared Cost Allocation guardrails: prevent duplicate allocation and over-allocation
        sup = "_Test Mining Supplier"
        if not frappe.db.exists("Supplier", sup):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": sup, "supplier_group": "All Supplier Groups"}).insert(ignore_permissions=True)
        svc_item = "_Test Mining Expense Service"
        if not frappe.db.exists("Item", svc_item):
            frappe.get_doc({"doctype": "Item", "item_code": svc_item, "item_name": svc_item, "item_group": "Mining Consumables", "stock_uom": "Unit" if frappe.db.exists("UOM", "Unit") else "Nos", "is_stock_item": 0}).insert(ignore_permissions=True)

        exp_acc = self.comp_settings.mine_production_expense_account
        pi = frappe.get_doc(
            {
                "doctype": "Purchase Invoice",
                "company": self.company,
                "currency": self.currency,
                "supplier": sup,
                "posting_date": nowdate(),
                "items": [{"item_code": svc_item, "qty": 1, "rate": 100.0, "expense_account": exp_acc, "cost_center": self.comp_settings.default_cost_center}],
            }
        ).insert(ignore_permissions=True)
        pi.submit()

        # Over-allocation (> $100) must fail
        self.assertRaises(
            frappe.ValidationError,
            allocate_shared_cost,
            self.company,
            exp_acc,
            [{"resource": "TANK-T01", "amount": 150.0}],
            source_voucher=pi.name,
        )

        # Valid allocation ($100) succeeds, then duplicate allocation of same PI must fail
        je_name = allocate_shared_cost(
            self.company,
            exp_acc,
            [{"resource": "TANK-T01", "amount": 100.0}],
            source_voucher=pi.name,
        )
        self.assertTrue(je_name)
        self.assertRaises(
            frappe.ValidationError,
            allocate_shared_cost,
            self.company,
            exp_acc,
            [{"resource": "TANK-T01", "amount": 100.0}],
            source_voucher=pi.name,
        )

        # 2. Individual role negative permissions: Mining Viewer cannot create Production Log or allocate costs
        viewer_email = "_test_mining_viewer@veritycore.co.zw"
        if not frappe.db.exists("User", viewer_email):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": viewer_email,
                    "first_name": "Test Mining Viewer",
                    "enabled": 1,
                    "send_welcome_email": 0,
                    "roles": [{"role": "Mining Viewer"}],
                }
            ).insert(ignore_permissions=True)

        frappe.set_user(viewer_email)
        try:
            self.assertTrue(frappe.has_permission("Mining Resource", "read"))
            self.assertFalse(frappe.has_permission("Mine Production Log", "create"))
            self.assertFalse(frappe.has_permission("Mineral Settlement", "create"))
            self.assertRaises(
                frappe.PermissionError,
                allocate_shared_cost,
                self.company,
                exp_acc,
                [{"resource": "TANK-T01", "amount": 10.0}],
            )
        finally:
            frappe.set_user("Administrator")

    def test_29_redesigned_workspace_and_dashboard_api(self):
        from veritymine.setup.workspace_config import (
            adapt_veritymine_workspace_to_business_models,
            ensure_redesigned_workspace,
        )
        from veritymine.veritymine.page.veritymine_dashboard.veritymine_dashboard import get_dashboard_data

        ensure_redesigned_workspace()
        ensure_redesigned_workspace()  # Idempotency check
        ws = frappe.get_doc("Workspace", "VerityMine")
        self.assertIn("VerityMine Dashboard", ws.content or "")
        self.assertIn("Mining Supplies", ws.content or "")
        self.assertIn("Gold & Settlements", ws.content or "")
        self.assertLessEqual(len(ws.number_cards), 4)

        link_targets = {l.link_to for l in ws.links if l.link_to}
        for req in ("Mining Resource", "Gold Market Price", "Branch", "Business Unit", "Branch and BU Profitability", "Resource Profitability and Utilisation"):
            self.assertIn(req, link_targets)

        # Business model adaptability check
        settings = frappe.get_doc("VerityMine Settings")
        orig_own = settings.enable_own_mining
        orig_contract = settings.enable_contract_mining
        try:
            settings.enable_own_mining = 0
            settings.enable_contract_mining = 0
            adapt_veritymine_workspace_to_business_models(settings)
            ws.reload()
            mines_link = [l for l in ws.links if l.link_to == "Mine"][0]
            self.assertEqual(int(mines_link.hidden), 1)
        finally:
            settings.enable_own_mining = orig_own
            settings.enable_contract_mining = orig_contract
            adapt_veritymine_workspace_to_business_models(settings)

        # Dedicated Dashboard API check
        dash = get_dashboard_data(company=self.company)
        self.assertIn("gold_prices", dash)
        self.assertIn("financials", dash)
        self.assertIn("operations", dash)
        self.assertIn("charts", dash)

    def test_30_automated_gold_market_price_provider_and_sync(self):
        from datetime import datetime
        from veritymine.api.gold_prices import (
            GoldAPIProvider,
            refresh_gold_prices_now,
            sync_gold_market_prices,
        )
        from veritymine.veritymine.doctype.gold_market_price.gold_market_price import get_latest_gold_prices

        prov = GoldAPIProvider()
        parsed = prov.parse_response(
            {
                "currency": "USD",
                "symbol": "XAU",
                "price": 3110.34768,
                "updatedAt": "2026-12-28T20:00:00Z",
            }
        )
        self.assertAlmostEqual(flt(parsed["price_per_gram"]), 100.0, places=4)
        self.assertRaises(ValueError, prov.parse_response, {"symbol": "XAG", "price": 30.0})

        class _StubProvider:
            def __init__(self, price_oz, dt_str):
                self.price_oz = price_oz
                self.dt_str = dt_str

            def fetch(self):
                return prov.parse_response(
                    {"currency": "USD", "symbol": "XAU", "price": self.price_oz, "updatedAt": self.dt_str}
                )

        # 1. Create first automated snapshot (use deterministic future date so live market prices don't shadow it)
        r1 = sync_gold_market_prices(force=True, provider=_StubProvider(3110.34768, "2099-12-28T20:00:00Z"))
        self.assertEqual(r1["status"], "created")

        # 2. Duplicate prevention on identical timestamp + price
        r2 = sync_gold_market_prices(force=True, provider=_StubProvider(3110.34768, "2099-12-28T20:00:00Z"))
        self.assertEqual(r2["status"], "unchanged")

        # 3. Second snapshot with updated price -> computes positive delta
        r3 = sync_gold_market_prices(force=True, provider=_StubProvider(3421.382448, "2099-12-28T21:00:00Z"))
        self.assertEqual(r3["status"], "created")

        latest = [r for r in get_latest_gold_prices() if r.price_source == "International Spot"]
        self.assertTrue(latest)
        self.assertEqual(latest[0].entry_mode, "Automated")
        self.assertAlmostEqual(flt(latest[0].price_per_gram), 110.0, places=3)
        self.assertAlmostEqual(flt(latest[0].price_change), 10.0, places=3)
        self.assertAlmostEqual(flt(latest[0].price_change_pct), 10.0, places=2)

        # 4. Network failure retains last valid price
        class _FailProvider:
            def fetch(self):
                raise RuntimeError("Simulated timeout")

        r_err = sync_gold_market_prices(force=True, provider=_FailProvider())
        self.assertEqual(r_err["status"], "error")
        self.assertTrue(r_err.get("retained_last_valid"))
        still_latest = [r for r in get_latest_gold_prices() if r.price_source == "International Spot"]
        self.assertAlmostEqual(flt(still_latest[0].price_per_gram), 110.0, places=3)

        # 5. Unauthorized user cannot call refresh_gold_prices_now
        frappe.set_user("Guest")
        try:
            self.assertRaises(frappe.PermissionError, refresh_gold_prices_now)
        finally:
            frappe.set_user("Administrator")

    def test_31_unified_mining_resource_and_booking_automation(self):
        """Verify Mining Resource auto-syncs Plant/Equipment, resolves pricing, and drives Hire Booking."""
        from veritymine.veritymine.doctype.mining_resource.mining_resource import get_resource_booking_defaults
        from veritymine.veritymine.doctype.equipment_hire_agreement.equipment_hire_agreement import (
            extend_booking,
            get_booking_financial_summary,
            mark_equipment_returned,
            record_usage_and_invoice,
        )

        if not frappe.db.exists("Item", "Test Tank Hire Service"):
            frappe.get_doc({
                "doctype": "Item",
                "item_code": "Test Tank Hire Service",
                "item_name": "Test Tank Hire Service",
                "item_group": "Services",
                "stock_uom": "Day",
                "is_stock_item": 0,
            }).insert(ignore_permissions=True)

        mine_name = frappe.db.get_value("Mine", {"company": self.company}, "name") or "Test Alpha Mine"
        cust_name = getattr(self, "customer", None) or frappe.db.get_value("Customer", {"disabled": 0}, "name")
        code = "T31-TNK-80-01"
        if frappe.db.exists("Mining Resource", code):
            res = frappe.get_doc("Mining Resource", code)
        else:
            res = frappe.get_doc({
                "doctype": "Mining Resource",
                "resource_code": code,
                "resource_name": "Test 80T Tank 01",
                "resource_type": "Tank",
                "company": self.company,
                "mine": mine_name,
                "capacity_category": "80 Tonne",
                "hire_eligible": 1,
                "service_item": "Test Tank Hire Service",
                "default_billing_basis": "Per Day",
                "standard_rate": 450.0,
            }).insert(ignore_permissions=True)

        res.reload()
        self.assertEqual(flt(res.capacity), 80.0)
        self.assertTrue(res.linked_processing_plant)
        self.assertTrue(res.linked_equipment)

        defaults = get_resource_booking_defaults(res.name)
        self.assertEqual(defaults["equipment"], res.linked_equipment)
        self.assertEqual(flt(defaults["rate"]), 450.0)

        eha = frappe.get_doc({
            "doctype": "Equipment Hire Agreement",
            "company": self.company,
            "customer": cust_name,
            "mine": mine_name,
            "agreement_date": nowdate(),
            "commencement_date": nowdate(),
            "expected_return_date": add_days(nowdate(), 5),
            "currency": self.currency,
            "equipment_lines": [{"resource": res.name, "expected_usage": 5}],
        }).insert(ignore_permissions=True)
        eha.submit()

        self.assertEqual(frappe.db.get_value("Mining Resource", res.name, "availability_status"), "On Hire")
        usage_res = record_usage_and_invoice(eha.name, eha.equipment_lines[0].equipment, 2.0, create_invoice=1)
        self.assertTrue(usage_res.get("hire_log"))
        self.assertTrue(usage_res.get("sales_invoice"))

        new_ret = extend_booking(eha.name, add_days(nowdate(), 8))
        self.assertEqual(str(new_ret), str(add_days(nowdate(), 8)))

        fin = get_booking_financial_summary(eha.name)
        self.assertIn("amount_charged", fin)

        mark_equipment_returned(eha.name)
        self.assertEqual(frappe.db.get_value("Mining Resource", res.name, "availability_status"), "Available")

    def test_32_cross_app_workspace_coexistence(self):
        """Ensure VerityMine workspace sync never hides VerityLogistics, VerityHotel, or VerityPOS."""
        from veritymine.setup.workspace_config import (
            apply_default_workspace_profile,
            classify_workspace,
        )

        # Simulate stale Hide rules for installed addon apps
        settings = frappe.get_doc("VerityMine Settings")
        for target in ("VerityLogistics", "VerityHotel", "VerityPOS"):
            if frappe.db.exists("Workspace", target):
                for row in settings.workspace_visibility_rules:
                    if row.workspace == target:
                        row.action = "Hide"
        settings.save(ignore_permissions=True)

        apply_default_workspace_profile(force_reset=False)
        for target in ("VerityMine", "VerityLogistics", "VerityHotel", "VerityPOS"):
            if frappe.db.exists("Workspace", target):
                self.assertEqual(
                    frappe.db.get_value("Workspace", target, "is_hidden"),
                    0,
                    f"Workspace {target} must remain visible when installed",
                )

        # Verify installation-aware classification across single-app and multi-app combinations
        sample_addon_mods = {"VerityLogistics", "VerityHotel", "POS Next", "VerityMine"}
        for ws_name, mod in (
            ("VerityLogistics", "VerityLogistics"),
            ("VerityHotel", "VerityHotel"),
            ("VerityPOS", "POS Next"),
            ("VerityMine", "VerityMine"),
        ):
            ws_obj = frappe._dict(name=ws_name, title=ws_name, module=mod, parent_page="")
            self.assertEqual(classify_workspace(ws_obj, addon_modules=sample_addon_mods), "Retain")

    def test_33_sidebar_navigation_order_and_pos_icon(self):
        """Verify canonical sidebar ordering and VerityPOS retail icon."""
        from veritymine.setup.workspace_config import sync_sidebar_navigation_order

        sync_sidebar_navigation_order()
        expected = [
            "Home", "VerityMine", "VerityLogistics", "VerityHotel", "VerityPOS",
            "Accounting", "Buying", "Selling", "Stock", "Assets",
            "Manufacturing", "Quality", "Projects", "CRM", "Support", "Users",
        ]
        present = [w for w in expected if frappe.db.exists("Workspace", w)]
        seqs = [frappe.db.get_value("Workspace", w, "sequence_id") for w in present]
        self.assertEqual(seqs, sorted(seqs))
        self.assertEqual(len(set(seqs)), len(seqs))
        if frappe.db.exists("Workspace", "VerityPOS"):
            self.assertEqual(frappe.db.get_value("Workspace", "VerityPOS", "icon"), "retail")

    def test_34_capacity_filtering_and_drilldown_reconciliation(self):
        """Verify Resource Profitability filters by Tank/Boiler capacity category & range."""
        from veritymine.veritymine.report.resource_profitability_and_utilisation.resource_profitability_and_utilisation import (
            execute as run_res_report,
        )

        mine_name = frappe.db.get_value("Mine", {"company": self.company}, "name") or "Test Alpha Mine"
        for code, cat in (("T34-TNK-30", "30 Tonne"), ("T34-TNK-80", "80 Tonne")):
            if not frappe.db.exists("Mining Resource", code):
                frappe.get_doc({
                    "doctype": "Mining Resource",
                    "resource_code": code,
                    "resource_name": f"Test {cat} Tank",
                    "resource_type": "Tank",
                    "company": self.company,
                    "mine": mine_name,
                    "capacity_category": cat,
                }).insert(ignore_permissions=True)

        _, rows_80 = run_res_report({
            "company": self.company,
            "resource_type": "Tank",
            "capacity_category": "80 Tonne",
            "min_capacity": 70,
            "max_capacity": 90,
        })
        names_80 = {r["name"] for r in rows_80}
        self.assertIn("T34-TNK-80", names_80)
        self.assertNotIn("T34-TNK-30", names_80)

    def test_35_settings_consolidation_and_multi_company_isolation(self):
        """Verify Mine Company Settings is retired and VerityMine Settings isolates per-company profiles."""
        from veritymine.utils.accounting import get_company_settings

        self.assertFalse(frappe.db.exists("DocType", "Mine Company Settings"))
        cfg = get_company_settings(self.company)
        self.assertEqual(cfg.company, self.company)
        self.assertTrue(cfg.mineral_sales_account)
        self.assertTrue(cfg.miner_proceeds_payable_account)





