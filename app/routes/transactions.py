from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.accounting import create_transaction, parse_date, post_transaction
from app.models import Account, Transaction
from app.security import permission_required

bp = Blueprint("transactions", __name__, url_prefix="/transactions")


@bp.route("/", methods=["GET", "POST"])
@permission_required("record_transactions")
def index():
    accounts = Account.query.filter_by(active=True, is_deleted=False).order_by(Account.code).all()
    if request.method == "POST":
        lines = [
            {"account_id": request.form["debit_account_id"], "debit": request.form["amount"], "credit": 0},
            {"account_id": request.form["credit_account_id"], "debit": 0, "credit": request.form["amount"]},
        ]
        try:
            transaction = create_transaction(
                parse_date(request.form["date"]),
                request.form["reference"],
                request.form.get("description"),
                request.form["transaction_type"],
                lines,
                current_user.id,
                request.form.get("status", "draft"),
                tax_component=request.form.get("tax_component") or 0,
            )
            db.session.commit()
            flash(f"Transaction {transaction.reference} saved.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        return redirect(url_for("transactions.index"))
    transactions = Transaction.query.filter_by(is_deleted=False).order_by(Transaction.date.desc(), Transaction.id.desc()).limit(100).all()
    return render_template("transactions/index.html", transactions=transactions, accounts=accounts)


@bp.post("/<int:transaction_id>/post")
@permission_required("approve_transactions")
def post(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    try:
        post_transaction(transaction, current_user.id)
        db.session.commit()
        flash("Transaction posted.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("transactions.index"))
