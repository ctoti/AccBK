# Database Schema

The first version uses SQLite through SQLAlchemy models in `app/models.py`.

Core tables:

- `users`, `roles`, `permissions`, `role_permissions`
- `business_profile`
- `chart_of_accounts`
- `customers`, `suppliers`
- `invoices`, `invoice_items`, `invoice_payments`
- `bills`, `bill_items`, `bill_payments`
- `transactions`, `transaction_lines`
- `journal_entries`, `journal_entry_lines`
- `bank_accounts`, `bank_transactions`, `reconciliations`
- `tax_rates`, `tax_periods`, `tax_returns`
- `attachments`
- `audit_logs`

Important relationships:

- Users belong to roles; roles have permissions.
- Transactions have many transaction lines.
- Each transaction line references one chart-of-accounts account.
- Invoices and bills create posted accounting transactions.
- Invoice and bill payments create posted payment transactions.
- Journal entries may create a linked posted transaction.
- Bank accounts map to ledger asset accounts.
- Tax returns belong to tax periods.

Integrity rules:

- Posted transactions are balanced before saving or posting.
- Reports filter out draft and soft-deleted transactions.
- Source modules keep a `transaction_id` link for traceability.
- Audit logs record user, action, entity type, entity id, details, and timestamp.

