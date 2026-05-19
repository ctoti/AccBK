# System Requirements Specification

## Scope

AccBK records small-business accounting data, maintains a chart of accounts, posts balanced double-entry transactions, manages sales and purchases, reconciles bank balances, prepares tax worksheets, and generates financial reports.

## Functional Requirements

- Authenticate users with hashed passwords and session management.
- Support Administrator, Accountant, Business Owner, Data Entry Officer, and Viewer roles.
- Store role permissions for viewing, editing, posting, approval, export, and administration.
- Maintain business profile, tax settings, bank details, and financial year dates.
- Maintain accounts for Assets, Liabilities, Equity, Income, Cost of Sales, Expenses, Tax Payable, and Tax Receivable.
- Enforce double-entry rules: at least two accounts and equal debits and credits.
- Record draft and posted transactions; reports use posted records only.
- Manage customers, suppliers, invoices, bills, payments, bank accounts, bank imports, and reconciliations.
- Generate Trial Balance, General Ledger, Profit and Loss, Balance Sheet, Receivables, Payables, Tax Worksheet, and Audit Trail reports.
- Export major reports to CSV, Excel, and PDF.
- Track tax collected, tax paid, net tax payable, and supporting transactions.
- Record audit logs for security and accounting actions.
- Provide a dashboard and assistant for financial questions and summaries.

## Non-Functional Requirements

- Local-first deployment using Flask and SQLite.
- Secure password hashing through Werkzeug.
- Soft deletion support on business records.
- Modular structure that can later support multi-business tenancy and cloud databases.
- Accounting calculations must be traceable to source transactions.

