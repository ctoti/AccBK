from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.accounting import create_transaction, money, parse_date
from app.audit import log_action
from app.models import Account, Bill, BillItem, BillPayment, Supplier
from app.security import permission_required

bp = Blueprint("bills", __name__, url_prefix="/bills")


def account_by_code(code):
    return Account.query.filter_by(code=code).first()


@bp.route("/", methods=["GET", "POST"])
@permission_required("manage_purchases")
def index():
    suppliers = Supplier.query.filter_by(is_deleted=False).order_by(Supplier.name).all()
    expense_accounts = Account.query.filter(Account.account_type.in_(["Expenses", "Cost of Sales"]), Account.is_deleted.is_(False)).order_by(Account.code).all()
    if request.method == "POST":
        subtotal = money(request.form["quantity"]) * money(request.form["unit_price"])
        tax = money(request.form.get("tax_amount") or 0)
        total = subtotal + tax
        bill = Bill(
            bill_number=request.form["bill_number"],
            supplier_id=request.form["supplier_id"],
            bill_date=parse_date(request.form["bill_date"]),
            due_date=parse_date(request.form.get("due_date")),
            expense_category_id=request.form["expense_category_id"],
            tax_amount=tax,
            total_amount=total,
        )
        bill.items.append(BillItem(description=request.form["description"], quantity=money(request.form["quantity"]), unit_price=money(request.form["unit_price"]), tax_amount=tax))
        db.session.add(bill)
        ap = account_by_code("2000")
        tax_recv = account_by_code("2300")
        lines = [{"account_id": bill.expense_category_id, "debit": subtotal, "credit": 0}, {"account_id": ap.id, "debit": 0, "credit": total}]
        if tax:
            lines.append({"account_id": tax_recv.id, "debit": tax, "credit": 0})
        transaction = create_transaction(bill.bill_date, bill.bill_number, f"Bill {bill.bill_number}", "Bill", lines, current_user.id, "posted", "bill", bill.id, tax)
        bill.transaction_id = transaction.id
        db.session.flush()
        log_action("create", "Bill", bill.id, bill.bill_number)
        db.session.commit()
        flash("Bill created and posted.", "success")
        return redirect(url_for("bills.index"))
    return render_template("bills/index.html", bills=Bill.query.filter_by(is_deleted=False).order_by(Bill.bill_date.desc()).all(), suppliers=suppliers, expense_accounts=expense_accounts)


@bp.post("/<int:bill_id>/payments")
@permission_required("manage_purchases")
def payment(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    amount = money(request.form["amount"])
    payment = BillPayment(bill=bill, date=parse_date(request.form["date"]), amount=amount, reference=request.form.get("reference"))
    db.session.add(payment)
    bank = account_by_code("1000")
    ap = account_by_code("2000")
    transaction = create_transaction(payment.date, payment.reference or f"PAY-{bill.bill_number}", f"Payment for bill {bill.bill_number}", "Bill Payment", [{"account_id": ap.id, "debit": amount, "credit": 0}, {"account_id": bank.id, "debit": 0, "credit": amount}], current_user.id, "posted", "bill_payment", bill.id)
    payment.transaction_id = transaction.id
    paid = sum(Decimal(p.amount or 0) for p in bill.payments) + amount
    bill.payment_status = "paid" if paid >= Decimal(bill.total_amount or 0) else "partial"
    db.session.flush()
    log_action("create", "BillPayment", payment.id, bill.bill_number)
    db.session.commit()
    flash("Bill payment recorded.", "success")
    return redirect(url_for("bills.index"))
