# Technical Architecture

## Stack

- Frontend: HTML, CSS, Tailwind CSS.
- Backend: Python Flask blueprints.
- Database: SQLite via Flask-SQLAlchemy.
- Authentication: Flask-Login and Werkzeug password hashing.
- Reports: SQLAlchemy queries with CSV, XLSX, and PDF exports.

## Modules

- `auth`: login, logout, user creation, roles.
- `business`: business profile.
- `accounts`: chart of accounts.
- `transactions`: direct double-entry transactions.
- `journals`: manual journal entries.
- `parties`: customers and suppliers.
- `invoices`: sales invoices and receipt posting.
- `bills`: supplier bills and payment posting.
- `bank`: bank setup, CSV import, reconciliation.
- `tax`: tax rates, periods, tax return worksheets.
- `reports`: accounting report views and exports.
- `assistant`: deterministic local financial assistant and future AI integration point.

## Accounting Logic

`app/accounting.py` is the service boundary for posting and reporting. It validates:

- Every transaction has at least two lines.
- Total debits equal total credits.
- Posted reports only include `transactions.status == "posted"` and `is_deleted == False`.
- Opening balances are included in account balances.

## Future Cloud Upgrade

The current modular design can evolve by adding:

- `business_id` to transactional tables for multi-business tenancy.
- PostgreSQL as the production database.
- Flask-Migrate/Alembic migrations.
- Object storage for attachments.
- API endpoints and background jobs.
- External identity provider or MFA.
