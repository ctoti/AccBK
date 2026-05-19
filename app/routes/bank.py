import csv
from decimal import Decimal
from io import TextIOWrapper

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import db
from app.accounting import account_balances, parse_date
from app.audit import log_action
from app.models import Account, BankAccount, BankTransaction, Reconciliation
from app.security import permission_required

bp = Blueprint("bank", __name__, url_prefix="/bank")


@bp.route("/", methods=["GET", "POST"])
@permission_required("manage_bank")
def index():
    accounts = Account.query.filter_by(account_type="Assets", is_deleted=False).order_by(Account.code).all()
    if request.method == "POST":
        bank = BankAccount(name=request.form["name"], account_number=request.form.get("account_number"), account_id=request.form["account_id"], opening_balance=request.form.get("opening_balance") or 0)
        db.session.add(bank)
        db.session.flush()
        log_action("create", "BankAccount", bank.id, bank.name)
        db.session.commit()
        flash("Bank account saved.", "success")
        return redirect(url_for("bank.index"))
    return render_template("bank/index.html", bank_accounts=BankAccount.query.filter_by(is_deleted=False).all(), accounts=accounts)


@bp.route("/transactions", methods=["GET", "POST"])
@permission_required("manage_bank")
def transactions():
    bank_accounts = BankAccount.query.filter_by(is_deleted=False).all()
    if request.method == "POST":
        if request.files.get("file"):
            file = TextIOWrapper(request.files["file"].stream, encoding="utf-8")
            reader = csv.DictReader(file)
            for row in reader:
                db.session.add(BankTransaction(bank_account_id=request.form["bank_account_id"], date=parse_date(row["date"]), description=row.get("description"), reference=row.get("reference"), amount=Decimal(row["amount"])))
            log_action("import", "BankTransaction", details="CSV import")
        else:
            db.session.add(BankTransaction(bank_account_id=request.form["bank_account_id"], date=parse_date(request.form["date"]), description=request.form.get("description"), reference=request.form.get("reference"), amount=Decimal(request.form["amount"])))
            log_action("create", "BankTransaction", details=request.form.get("reference"))
        db.session.commit()
        flash("Bank transaction data saved.", "success")
        return redirect(url_for("bank.transactions"))
    return render_template("bank/transactions.html", bank_transactions=BankTransaction.query.filter_by(is_deleted=False).order_by(BankTransaction.date.desc()).all(), bank_accounts=bank_accounts)


@bp.route("/reconcile", methods=["GET", "POST"])
@permission_required("manage_bank")
def reconcile():
    bank_accounts = BankAccount.query.filter_by(is_deleted=False).all()
    if request.method == "POST":
        bank = BankAccount.query.get_or_404(request.form["bank_account_id"])
        balance = account_balances(end=request.form["statement_date"]).get(bank.account_id, {}).get("net", Decimal("0.00"))
        statement = Decimal(request.form["statement_balance"])
        reconciliation = Reconciliation(bank_account_id=bank.id, statement_date=parse_date(request.form["statement_date"]), statement_balance=statement, system_balance=balance, difference=statement - balance)
        db.session.add(reconciliation)
        db.session.flush()
        log_action("create", "Reconciliation", reconciliation.id, bank.name)
        db.session.commit()
        flash("Reconciliation saved.", "success")
        return redirect(url_for("bank.reconcile"))
    return render_template("bank/reconcile.html", reconciliations=Reconciliation.query.order_by(Reconciliation.statement_date.desc()).all(), bank_accounts=bank_accounts)
