import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from veritymine.utils.accounting import (
    get_company_currency,
    get_company_settings,
    get_default_cost_center,
    get_validated_exchange_rate,
)
from veritymine.utils.dimensions import apply_dimensions_to_target, inherit_mining_dimensions
from veritymine.utils.security import assert_same_company, require_roles, validate_mine_hierarchy


class MineralSettlement(Document):
    def validate(self):
        inherit_mining_dimensions(self)
        validate_mine_hierarchy(company=self.company, mine=self.mine)
        assert_same_company(
            self.company,
            [
                ("Mining Support Agreement", "Mining Support Agreement", self.support_agreement),
                ("Mineral Dispatch", "Mineral Dispatch", self.mineral_dispatch),
                ("Purchase Invoice", "Purchase Invoice", self.purchase_invoice),
                ("Sales Invoice", "Sales Invoice", self.own_sales_invoice),
            ],
        )

        self.company_currency = get_company_currency(self.company)
        self.exchange_rate = get_validated_exchange_rate(
            self.currency, self.company_currency, self.settlement_date, self.exchange_rate
        )

        # Verify counterparty linkage
        if self.miner_customer and self.miner_supplier:
            linked_sup = frappe.db.get_value("Customer", self.miner_customer, "custom_linked_supplier")
            if linked_sup and linked_sup != self.miner_supplier:
                frappe.throw(
                    _("Counterparty mismatch: Customer {0} is linked to Supplier {1}, not {2}.").format(
                        self.miner_customer, linked_sup, self.miner_supplier
                    )
                )

        if flt(self.gross_settlement_value) < 0:
            frappe.throw(_("Gross Settlement Value cannot be negative."))

        self.net_proceeds_available = max(
            0.0,
            flt(self.gross_settlement_value)
            - flt(self.buyer_deductions)
            - flt(self.agency_fees)
            - flt(self.royalty_deductions)
            - flt(self.prior_payments_advances),
        )

        self._validate_allocations()

    def _validate_allocations(self):
        total_recovered = 0.0
        total_remaining = 0.0
        seen_invoices = set()

        for row in self.allocations:
            if row.sales_invoice in seen_invoices:
                frappe.throw(_("Duplicate Sales Invoice {0} in allocation table.").format(row.sales_invoice))
            seen_invoices.add(row.sales_invoice)

            si = frappe.db.get_value(
                "Sales Invoice",
                row.sales_invoice,
                ["company", "customer", "docstatus", "grand_total", "outstanding_amount", "debit_to", "currency"],
                as_dict=True,
            )
            if not si:
                frappe.throw(_("Sales Invoice {0} does not exist.").format(row.sales_invoice))
            if si.docstatus != 1:
                frappe.throw(_("Sales Invoice {0} must be submitted.").format(row.sales_invoice))
            if si.company != self.company:
                frappe.throw(_("Sales Invoice {0} belongs to company {1}, not {2}.").format(
                    row.sales_invoice, si.company, self.company
                ))
            if self.miner_customer and si.customer != self.miner_customer:
                frappe.throw(_("Sales Invoice {0} belongs to customer {1}, not {2}.").format(
                    row.sales_invoice, si.customer, self.miner_customer
                ))
            if si.currency != self.currency:
                frappe.throw(_("Sales Invoice {0} currency ({1}) must match Settlement currency ({2}).").format(
                    row.sales_invoice, si.currency, self.currency
                ))

            row.receivable_account = si.debit_to
            row.original_amount = flt(si.grand_total)
            row.outstanding_amount = flt(si.outstanding_amount)

            rec = flt(row.approved_recovery_amount)
            if rec < 0:
                frappe.throw(_("Row {0}: Approved Recovery cannot be negative.").format(row.idx))
            if rec > flt(row.outstanding_amount) + 0.0001:
                frappe.throw(
                    _("Row {0}: Approved Recovery ({1}) exceeds Sales Invoice {2} outstanding amount ({3}).").format(
                        row.idx, rec, row.sales_invoice, row.outstanding_amount
                    )
                )
            row.remaining_amount = max(0.0, flt(row.outstanding_amount) - rec)
            total_recovered += rec
            total_remaining += row.remaining_amount

        if total_recovered > flt(self.net_proceeds_available) + 0.0001:
            frappe.throw(
                _("Total Recovered Charges ({0}) cannot exceed Net Proceeds Available ({1}).").format(
                    total_recovered, self.net_proceeds_available
                )
            )

        self.total_recovered_charges = total_recovered
        self.net_payable_to_miner = max(0.0, flt(self.net_proceeds_available) - total_recovered)
        self.residual_unrecovered_receivables = total_remaining

    def on_submit(self):
        if self.approval_status != "Approved":
            frappe.throw(_("Mineral Settlement must be Approved before submission."))

        # Concurrency protection: lock referenced Sales Invoices for update
        for row in self.allocations:
            locked = frappe.db.sql(
                """
                SELECT outstanding_amount, docstatus
                FROM `tabSales Invoice`
                WHERE name = %s
                FOR UPDATE
                """,
                (row.sales_invoice,),
                as_dict=True,
            )[0]
            if locked.docstatus != 1:
                frappe.throw(_("Sales Invoice {0} is no longer submitted.").format(row.sales_invoice))
            if flt(row.approved_recovery_amount) > flt(locked.outstanding_amount) + 0.0001:
                frappe.throw(
                    _("Concurrent update detected: Sales Invoice {0} outstanding is now {1}.").format(
                        row.sales_invoice, locked.outstanding_amount
                    )
                )

        if self.settlement_scenario == "Agency Mineral Sale":
            self._post_agency_settlement()
        elif self.settlement_scenario in ("Principal Mineral Purchase", "Mineral Transfer in Settlement"):
            self._post_purchase_setoff()
        elif self.settlement_scenario == "Own Mineral Sale":
            self._post_own_sale_royalties()

        if self.support_agreement:
            from veritymine.veritymine.doctype.mining_support_agreement.mining_support_agreement import (
                get_agreement_balances,
            )
            get_agreement_balances(self.support_agreement)

    def on_cancel(self):
        for je_field in (
            "remittance_journal_entry",
            "recovery_journal_entry",
            "receipt_journal_entry",
            "royalty_journal_entry",
        ):
            je_name = self.get(je_field)
            if je_name and frappe.db.get_value("Journal Entry", je_name, "docstatus") == 1:
                frappe.get_doc("Journal Entry", je_name).cancel()

        if self.support_agreement:
            from veritymine.veritymine.doctype.mining_support_agreement.mining_support_agreement import (
                get_agreement_balances,
            )
            get_agreement_balances(self.support_agreement)

    def _post_agency_settlement(self):
        settings = get_company_settings(self.company, throw_if_missing=True)
        proceeds_payable_acc = settings.miner_proceeds_payable_account
        if not proceeds_payable_acc:
            frappe.throw(_("Miner Proceeds Payable Account must be configured for {0} in VerityMine Settings.").format(self.company))

        cost_center = get_default_cost_center(self.company, self.mine)
        gross_proceeds = flt(self.gross_settlement_value) - flt(self.buyer_deductions)

        # 1. Optional Bank Receipt of third-party proceeds (Debit Bank, Credit Miner Proceeds Payable)
        if self.record_bank_receipt_on_submit and gross_proceeds > 0:
            if not self.bank_account:
                frappe.throw(_("Bank / Cash Account is required to post Bank Receipt."))
            if not self.receipt_journal_entry:
                je = self._make_je(
                    voucher_type="Bank Entry",
                    user_remark=_("Agency mineral proceeds received for {0}").format(self.name),
                    accounts=[
                        {
                            "account": self.bank_account,
                            "debit_in_account_currency": gross_proceeds,
                            "cost_center": cost_center,
                        },
                        {
                            "account": proceeds_payable_acc,
                            "credit_in_account_currency": gross_proceeds,
                            "cost_center": cost_center,
                        },
                    ],
                )
                self.db_set("receipt_journal_entry", je.name)

        # 2. Authorised Cost Recovery (Debit Miner Proceeds Payable, Credit Customer Receivable per Sales Invoice)
        if flt(self.total_recovered_charges) > 0 and not self.recovery_journal_entry:
            accounts = [
                {
                    "account": proceeds_payable_acc,
                    "debit_in_account_currency": flt(self.total_recovered_charges),
                    "cost_center": cost_center,
                }
            ]
            for row in self.allocations:
                amt = flt(row.approved_recovery_amount)
                if amt <= 0:
                    continue
                accounts.append(
                    {
                        "account": row.receivable_account,
                        "party_type": "Customer",
                        "party": self.miner_customer,
                        "credit_in_account_currency": amt,
                        "reference_type": "Sales Invoice",
                        "reference_name": row.sales_invoice,
                        "cost_center": cost_center,
                    }
                )
            je = self._make_je(
                voucher_type="Journal Entry",
                user_remark=_("Authorised support charge recovery from agency proceeds ({0})").format(self.name),
                accounts=accounts,
            )
            self.db_set("recovery_journal_entry", je.name)

        # 3. Optional Remittance of Net Payable to Miner (Debit Miner Proceeds Payable, Credit Bank)
        if self.remit_net_payable_on_submit and flt(self.net_payable_to_miner) > 0:
            if not self.bank_account:
                frappe.throw(_("Bank / Cash Account is required to remit Net Payable to Miner."))
            if not self.remittance_journal_entry:
                je = self._make_je(
                    voucher_type="Bank Entry",
                    user_remark=_("Net mineral proceeds remitted to miner ({0})").format(self.name),
                    accounts=[
                        {
                            "account": proceeds_payable_acc,
                            "debit_in_account_currency": flt(self.net_payable_to_miner),
                            "cost_center": cost_center,
                        },
                        {
                            "account": self.bank_account,
                            "credit_in_account_currency": flt(self.net_payable_to_miner),
                            "cost_center": cost_center,
                        },
                    ],
                )
                self.db_set("remittance_journal_entry", je.name)

    def _post_purchase_setoff(self):
        if flt(self.total_recovered_charges) <= 0 or self.recovery_journal_entry:
            return
        if not self.purchase_invoice:
            frappe.throw(_("Purchase Invoice is required for Principal Purchase / Transfer set-off."))
        pi = frappe.db.get_value(
            "Purchase Invoice",
            self.purchase_invoice,
            ["docstatus", "supplier", "credit_to", "outstanding_amount"],
            as_dict=True,
        )
        if not pi or pi.docstatus != 1:
            frappe.throw(_("Purchase Invoice {0} must be submitted.").format(self.purchase_invoice))
        if self.miner_supplier and pi.supplier != self.miner_supplier:
            frappe.throw(_("Purchase Invoice {0} belongs to Supplier {1}, not {2}.").format(
                self.purchase_invoice, pi.supplier, self.miner_supplier
            ))
        if flt(self.total_recovered_charges) > flt(pi.outstanding_amount) + 0.0001:
            frappe.throw(
                _("Set-off amount ({0}) exceeds Purchase Invoice {1} outstanding ({2}).").format(
                    self.total_recovered_charges, self.purchase_invoice, pi.outstanding_amount
                )
            )

        cost_center = get_default_cost_center(self.company, self.mine)
        accounts = [
            {
                "account": pi.credit_to,
                "party_type": "Supplier",
                "party": pi.supplier,
                "debit_in_account_currency": flt(self.total_recovered_charges),
                "reference_type": "Purchase Invoice",
                "reference_name": self.purchase_invoice,
                "cost_center": cost_center,
            }
        ]
        for row in self.allocations:
            amt = flt(row.approved_recovery_amount)
            if amt <= 0:
                continue
            accounts.append(
                {
                    "account": row.receivable_account,
                    "party_type": "Customer",
                    "party": self.miner_customer,
                    "credit_in_account_currency": amt,
                    "reference_type": "Sales Invoice",
                    "reference_name": row.sales_invoice,
                    "cost_center": cost_center,
                }
            )
        je = self._make_je(
            voucher_type="Journal Entry",
            user_remark=_("Principal mineral purchase set-off ({0})").format(self.name),
            accounts=accounts,
        )
        self.db_set("recovery_journal_entry", je.name)

    def _post_own_sale_royalties(self):
        if flt(self.royalty_deductions) <= 0 or self.royalty_journal_entry:
            return
        settings = get_company_settings(self.company, throw_if_missing=True)
        if not settings.royalties_expense_account or not settings.royalties_payable_account:
            frappe.throw(_("Royalties Expense and Royalties Payable accounts must be configured."))
        cost_center = get_default_cost_center(self.company, self.mine)
        je = self._make_je(
            voucher_type="Journal Entry",
            user_remark=_("Statutory royalty accrual for {0}").format(self.name),
            accounts=[
                {
                    "account": settings.royalties_expense_account,
                    "debit_in_account_currency": flt(self.royalty_deductions),
                    "cost_center": cost_center,
                },
                {
                    "account": settings.royalties_payable_account,
                    "credit_in_account_currency": flt(self.royalty_deductions),
                    "cost_center": cost_center,
                },
            ],
        )
        self.db_set("royalty_journal_entry", je.name)

    def _make_je(self, voucher_type, user_remark, accounts):
        je = frappe.new_doc("Journal Entry")
        je.voucher_type = voucher_type
        je.company = self.company
        je.posting_date = self.settlement_date
        if voucher_type == "Bank Entry":
            je.cheque_no = self.name
            je.cheque_date = self.settlement_date
        je.user_remark = user_remark
        if frappe.db.has_column("Journal Entry", "custom_mine") and self.mine:
            je.custom_mine = self.mine
        if frappe.db.has_column("Journal Entry", "custom_mineral_settlement"):
            je.custom_mineral_settlement = self.name
        acc_currencies = {
            acc["account"]: frappe.get_cached_value("Account", acc["account"], "account_currency")
            for acc in accounts
        }
        needs_multi_currency = (self.currency != self.company_currency) or any(
            c and c != self.company_currency for c in acc_currencies.values()
        )
        if needs_multi_currency:
            je.multi_currency = 1

        for acc in accounts:
            row = je.append("accounts", acc)
            acc_curr = acc_currencies.get(acc["account"]) or self.company_currency
            if needs_multi_currency:
                row.account_currency = acc_curr
                if acc_curr == self.company_currency:
                    row.exchange_rate = 1.0
                elif acc_curr == self.currency:
                    row.exchange_rate = flt(self.exchange_rate)
                else:
                    row.exchange_rate = get_validated_exchange_rate(
                        acc_curr, self.company_currency, self.settlement_date
                    )

        apply_dimensions_to_target(je, source_doc=self)
        je.insert()
        je.submit()
        return je
