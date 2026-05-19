# Testing Plan

## Unit Tests

- Double-entry validation rejects one-sided entries.
- Debit and credit totals must match.
- Draft transactions do not affect reports.
- Soft-deleted transactions do not affect reports.
- Opening balances are included in Trial Balance and Balance Sheet.
- Invoice, bill, and payment workflows create expected transaction lines.
- Tax worksheets trace back to source transactions.

## Integration Tests

- Login and logout.
- Role access restrictions.
- Create business profile.
- Create account, transaction, journal, invoice, bill, bank transaction, tax period.
- Export reports as CSV, XLSX, and PDF.

## Manual Smoke Test

1. Log in as `admin`.
2. Create a customer and supplier.
3. Create an invoice and record payment.
4. Create a bill and record payment.
5. Open Trial Balance, Profit and Loss, Balance Sheet, and General Ledger.
6. Create a tax period and save the tax worksheet.
7. Import a bank CSV with columns `date,description,reference,amount`.
8. Run bank reconciliation.

