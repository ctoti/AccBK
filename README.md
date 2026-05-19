# AccBK Local Bookkeeping

AccBK is a local-first Flask and SQLite bookkeeping application for small businesses. It supports role-based access, business profiles, a chart of accounts, double-entry transactions, journals, customers, suppliers, invoices, bills, bank reconciliation, tax worksheets, reports, exports, dashboard insights, and an assistant screen.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open `http://127.0.0.1:5000` and log in with:

- Username: `admin`
- Password: `admin123`

Change the default password before using real data.

## Structure

- `app/models.py`: SQLite schema using SQLAlchemy.
- `app/accounting.py`: double-entry validation, posting, report queries, exports.
- `app/routes/`: Flask blueprints by module.
- `app/templates/`: Tailwind-powered UI pages.
- `docs/`: requirements, architecture, testing, and deployment notes.
