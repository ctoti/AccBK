from app import db
from app.models import Account, Permission, Role, TaxRate, User


PERMISSIONS = [
    "view_dashboard",
    "manage_users",
    "manage_business",
    "manage_accounts",
    "record_transactions",
    "approve_transactions",
    "manage_sales",
    "manage_purchases",
    "manage_bank",
    "manage_tax",
    "view_reports",
    "export_reports",
]

ROLES = {
    "Administrator": PERMISSIONS,
    "Accountant": [p for p in PERMISSIONS if p != "manage_users"],
    "Business Owner": [p for p in PERMISSIONS if p not in {"manage_users", "approve_transactions"}],
    "Data Entry Officer": ["view_dashboard", "record_transactions", "manage_sales", "manage_purchases", "manage_bank"],
    "Viewer": ["view_dashboard", "view_reports"],
}

DEFAULT_ACCOUNTS = [
    ("1000", "Cash at Bank", "Assets"),
    ("1100", "Accounts Receivable", "Assets"),
    ("1200", "Inventory", "Assets"),
    ("1500", "Equipment", "Assets"),
    ("2000", "Accounts Payable", "Liabilities"),
    ("2100", "Loans Payable", "Liabilities"),
    ("2200", "Tax Payable", "Tax Payable"),
    ("2300", "Tax Receivable", "Tax Receivable"),
    ("3000", "Owner Equity", "Equity"),
    ("3100", "Capital Contributions", "Equity"),
    ("3200", "Owner Drawings", "Equity"),
    ("4000", "Sales Income", "Income"),
    ("5000", "Cost of Sales", "Cost of Sales"),
    ("6000", "General Expenses", "Expenses"),
    ("6100", "Rent", "Expenses"),
    ("6200", "Utilities", "Expenses"),
    ("6300", "Wages", "Expenses"),
]


def seed_defaults():
    permissions = {}
    for code in PERMISSIONS:
        permission = Permission.query.filter_by(code=code).first()
        if not permission:
            permission = Permission(code=code, description=code.replace("_", " ").title())
            db.session.add(permission)
        permissions[code] = permission

    for name, codes in ROLES.items():
        role = Role.query.filter_by(name=name).first()
        if not role:
            role = Role(name=name)
            db.session.add(role)
        role.permissions = [permissions[code] for code in codes]

    if not User.query.filter_by(username="admin").first():
        admin_role = Role.query.filter_by(name="Administrator").first()
        admin = User(username="admin", email="admin@example.local", role=admin_role)
        admin.set_password("admin123")
        db.session.add(admin)

    for code, name, account_type in DEFAULT_ACCOUNTS:
        if not Account.query.filter_by(code=code).first():
            db.session.add(Account(code=code, name=name, account_type=account_type, active=True))

    if not TaxRate.query.filter_by(name="Standard").first():
        db.session.add(TaxRate(name="Standard", rate=0.10))

    db.session.commit()
