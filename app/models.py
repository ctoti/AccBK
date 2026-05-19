from datetime import date, datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_deleted = db.Column(db.Boolean, default=False, nullable=False)


role_permissions = db.Table(
    "role_permissions",
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id"), primary_key=True),
    db.Column("permission_id", db.Integer, db.ForeignKey("permissions.id"), primary_key=True),
)


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    permissions = db.relationship("Permission", secondary=role_permissions, back_populates="roles")


class Permission(db.Model):
    __tablename__ = "permissions"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.String(255))
    roles = db.relationship("Role", secondary=role_permissions, back_populates="permissions")


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    role = db.relationship("Role")
    active = db.Column(db.Boolean, default=True, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def has_permission(self, code):
        if self.role and self.role.name == "Administrator":
            return True
        return any(permission.code == code for permission in self.role.permissions)

    @property
    def is_active(self):
        return self.active


class BusinessProfile(TimestampMixin, db.Model):
    __tablename__ = "business_profile"
    id = db.Column(db.Integer, primary_key=True)
    business_name = db.Column(db.String(160), nullable=False)
    trading_name = db.Column(db.String(160))
    tax_identification_number = db.Column(db.String(80))
    registration_number = db.Column(db.String(80))
    address = db.Column(db.Text)
    contact_details = db.Column(db.Text)
    bank_account_details = db.Column(db.Text)
    financial_year_start = db.Column(db.Date, default=lambda: date(date.today().year, 1, 1))
    financial_year_end = db.Column(db.Date, default=lambda: date(date.today().year, 12, 31))
    tax_period_settings = db.Column(db.String(80), default="Quarterly")
    business_type = db.Column(db.String(80), default="Sole trader")


class Account(TimestampMixin, db.Model):
    __tablename__ = "chart_of_accounts"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(160), nullable=False)
    account_type = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text)
    parent_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"))
    parent = db.relationship("Account", remote_side=[id])
    opening_balance = db.Column(db.Numeric(14, 2), default=0)
    active = db.Column(db.Boolean, default=True, nullable=False)

    @property
    def normal_balance(self):
        return "debit" if self.account_type in {"Assets", "Expenses", "Cost of Sales", "Tax Receivable"} else "credit"


class Customer(TimestampMixin, db.Model):
    __tablename__ = "customers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(80))
    address = db.Column(db.Text)
    tax_number = db.Column(db.String(80))


class Supplier(TimestampMixin, db.Model):
    __tablename__ = "suppliers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(80))
    address = db.Column(db.Text)
    tax_number = db.Column(db.String(80))


class Transaction(TimestampMixin, db.Model):
    __tablename__ = "transactions"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    reference = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text)
    transaction_type = db.Column(db.String(60), nullable=False)
    status = db.Column(db.String(30), default="draft", nullable=False)
    tax_component = db.Column(db.Numeric(14, 2), default=0)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    source_type = db.Column(db.String(60))
    source_id = db.Column(db.Integer)
    lines = db.relationship("TransactionLine", back_populates="transaction", cascade="all, delete-orphan")


class TransactionLine(db.Model):
    __tablename__ = "transaction_lines"
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"), nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"), nullable=False)
    debit = db.Column(db.Numeric(14, 2), default=0, nullable=False)
    credit = db.Column(db.Numeric(14, 2), default=0, nullable=False)
    memo = db.Column(db.String(255))
    transaction = db.relationship("Transaction", back_populates="lines")
    account = db.relationship("Account")


class JournalEntry(TimestampMixin, db.Model):
    __tablename__ = "journal_entries"
    id = db.Column(db.Integer, primary_key=True)
    journal_number = db.Column(db.String(80), unique=True, nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    supporting_notes = db.Column(db.Text)
    approval_status = db.Column(db.String(30), default="draft", nullable=False)
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    lines = db.relationship("JournalEntryLine", back_populates="journal_entry", cascade="all, delete-orphan")


class JournalEntryLine(db.Model):
    __tablename__ = "journal_entry_lines"
    id = db.Column(db.Integer, primary_key=True)
    journal_entry_id = db.Column(db.Integer, db.ForeignKey("journal_entries.id"), nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"), nullable=False)
    debit = db.Column(db.Numeric(14, 2), default=0, nullable=False)
    credit = db.Column(db.Numeric(14, 2), default=0, nullable=False)
    memo = db.Column(db.String(255))
    journal_entry = db.relationship("JournalEntry", back_populates="lines")
    account = db.relationship("Account")


class Invoice(TimestampMixin, db.Model):
    __tablename__ = "invoices"
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(80), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    invoice_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date)
    tax_amount = db.Column(db.Numeric(14, 2), default=0)
    discount_amount = db.Column(db.Numeric(14, 2), default=0)
    total_amount = db.Column(db.Numeric(14, 2), default=0)
    payment_status = db.Column(db.String(30), default="unpaid")
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    customer = db.relationship("Customer")
    items = db.relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    payments = db.relationship("InvoicePayment", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Numeric(14, 2), default=1)
    unit_price = db.Column(db.Numeric(14, 2), default=0)
    tax_amount = db.Column(db.Numeric(14, 2), default=0)
    invoice = db.relationship("Invoice", back_populates="items")


class InvoicePayment(TimestampMixin, db.Model):
    __tablename__ = "invoice_payments"
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    reference = db.Column(db.String(80))
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    invoice = db.relationship("Invoice", back_populates="payments")


class Bill(TimestampMixin, db.Model):
    __tablename__ = "bills"
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(80), unique=True, nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=False)
    bill_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date)
    expense_category_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"))
    tax_amount = db.Column(db.Numeric(14, 2), default=0)
    total_amount = db.Column(db.Numeric(14, 2), default=0)
    payment_status = db.Column(db.String(30), default="unpaid")
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    supplier = db.relationship("Supplier")
    expense_category = db.relationship("Account")
    items = db.relationship("BillItem", back_populates="bill", cascade="all, delete-orphan")
    payments = db.relationship("BillPayment", back_populates="bill", cascade="all, delete-orphan")


class BillItem(db.Model):
    __tablename__ = "bill_items"
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bills.id"), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Numeric(14, 2), default=1)
    unit_price = db.Column(db.Numeric(14, 2), default=0)
    tax_amount = db.Column(db.Numeric(14, 2), default=0)
    bill = db.relationship("Bill", back_populates="items")


class BillPayment(TimestampMixin, db.Model):
    __tablename__ = "bill_payments"
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bills.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    reference = db.Column(db.String(80))
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    bill = db.relationship("Bill", back_populates="payments")


class BankAccount(TimestampMixin, db.Model):
    __tablename__ = "bank_accounts"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    account_number = db.Column(db.String(80))
    account_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"), nullable=False)
    opening_balance = db.Column(db.Numeric(14, 2), default=0)
    account = db.relationship("Account")


class BankTransaction(TimestampMixin, db.Model):
    __tablename__ = "bank_transactions"
    id = db.Column(db.Integer, primary_key=True)
    bank_account_id = db.Column(db.Integer, db.ForeignKey("bank_accounts.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(255))
    reference = db.Column(db.String(80))
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    reconciled = db.Column(db.Boolean, default=False, nullable=False)
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    bank_account = db.relationship("BankAccount")


class Reconciliation(TimestampMixin, db.Model):
    __tablename__ = "reconciliations"
    id = db.Column(db.Integer, primary_key=True)
    bank_account_id = db.Column(db.Integer, db.ForeignKey("bank_accounts.id"), nullable=False)
    statement_date = db.Column(db.Date, nullable=False)
    statement_balance = db.Column(db.Numeric(14, 2), nullable=False)
    system_balance = db.Column(db.Numeric(14, 2), nullable=False)
    difference = db.Column(db.Numeric(14, 2), nullable=False)
    status = db.Column(db.String(30), default="open")
    bank_account = db.relationship("BankAccount")


class TaxRate(TimestampMixin, db.Model):
    __tablename__ = "tax_rates"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    rate = db.Column(db.Numeric(8, 4), nullable=False)
    sales_tax_account_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"))
    purchase_tax_account_id = db.Column(db.Integer, db.ForeignKey("chart_of_accounts.id"))
    active = db.Column(db.Boolean, default=True, nullable=False)


class TaxPeriod(TimestampMixin, db.Model):
    __tablename__ = "tax_periods"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), default="open")


class TaxReturn(TimestampMixin, db.Model):
    __tablename__ = "tax_returns"
    id = db.Column(db.Integer, primary_key=True)
    tax_period_id = db.Column(db.Integer, db.ForeignKey("tax_periods.id"), nullable=False)
    tax_collected = db.Column(db.Numeric(14, 2), default=0)
    tax_paid = db.Column(db.Numeric(14, 2), default=0)
    net_tax_payable = db.Column(db.Numeric(14, 2), default=0)
    status = db.Column(db.String(30), default="draft")
    prepared_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    period = db.relationship("TaxPeriod")


class Attachment(TimestampMixin, db.Model):
    __tablename__ = "attachments"
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    path = db.Column(db.String(500), nullable=False)
    source_type = db.Column(db.String(60), nullable=False)
    source_id = db.Column(db.Integer, nullable=False)
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    user = db.relationship("User")
