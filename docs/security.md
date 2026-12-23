# VerityMine Security & Internal Controls

- **Server-Side Role Enforcement**: All whitelisted APIs enforce `veritymine.utils.security.require_roles` and DocType permissions separate preparation, verification, approval, and accounting submission.
- **Multi-Company Isolation**: `assert_same_company` and `validate_mine_hierarchy` prevent cross-company and cross-mine document linking.
- **Concurrency & Idempotency**: `Mineral Settlement.on_submit` locks referenced `Sales Invoice` rows using `SELECT ... FOR UPDATE` and checks live `outstanding_amount` to prevent concurrent double-recovery.
- **SQL Injection Prevention**: All database queries use parameterised queries (`%(param)s` / `%s`) and `@frappe.validate_and_sanitize_search_inputs`.
- **No Hardcoded Secrets or Unsafe Execution**: Zero embedded credentials, tokens, shell execution, or unauthenticated guest endpoints.

