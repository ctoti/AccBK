from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.accounting import create_transaction, money, parse_date
from app.audit import log_action
from app.models import Account, Customer, Invoice, InvoiceItem, InvoicePayment
from app.security import permission_required

bp = Blueprint("invoices", __name__, url_prefix="/invoices")


def account_by_code(code):
    return Account.query.filter_by(code=code).first()


@bp.route("/", methods=["GET", "POST"])
@permission_required("manage_sales")
def index():
    customers = Customer.query.filter_by(is_deleted=False).order_by(Customer.name).all()
    if request.method == "POST":
        subtotal = money(request.form["quantity"]) * money(request.form["unit_price"])
        tax = money(request.form.get("tax_amount") or 0)
        discount = money(request.form.get("discount_amount") or 0)
        total = subtotal + tax - discount
        invoice = Invoice(
            invoice_number=request.form["invoice_number"],
            customer_id=request.form["customer_id"],
            invoice_date=parse_date(request.form["invoice_date"]),
            due_date=parse_date(request.form.get("due_date")),
            tax_amount=tax,
            discount_amount=discount,
            total_amount=total,
        )
        invoice.items.append(InvoiceItem(description=request.form["description"], quantity=money(request.form["quantity"]), unit_price=money(request.form["unit_price"]), tax_amount=tax))
        db.session.add(invoice)
        ar = account_by_code("1100")
        sales = account_by_code("4000")
        tax_payable = account_by_code("2200")
        lines = [{"account_id": ar.id, "debit": total, "credit": 0}, {"account_id": sales.id, "debit": 0, "credit": subtotal - discount}]
        if tax:
            lines.append({"account_id": tax_payable.id, "debit": 0, "credit": tax})
        transaction = create_transaction(invoice.invoice_date, invoice.invoice_number, f"Invoice {invoice.invoice_number}", "Invoice", lines, current_user.id, "posted", "invoice", invoice.id, tax)
        invoice.transaction_id = transaction.id
        db.session.flush()
        log_action("create", "Invoice", invoice.id, invoice.invoice_number)
        db.session.commit()
        flash("Invoice created and posted.", "success")
        return redirect(url_for("invoices.index"))
    return render_template("invoices/index.html", invoices=Invoice.query.filter_by(is_deleted=False).order_by(Invoice.invoice_date.desc()).all(), customers=customers)


@bp.post("/<int:invoice_id>/payments")
@permission_required("manage_sales")
def payment(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    amount = money(request.form["amount"])
    payment = InvoicePayment(invoice=invoice, date=parse_date(request.form["date"]), amount=amount, reference=request.form.get("reference"))
    db.session.add(payment)
    bank = account_by_code("1000")
    ar = account_by_code("1100")
    transaction = create_transaction(payment.date, payment.reference or f"PAY-{invoice.invoice_number}", f"Payment for invoice {invoice.invoice_number}", "Invoice Payment", [{"account_id": bank.id, "debit": amount, "credit": 0}, {"account_id": ar.id, "debit": 0, "credit": amount}], current_user.id, "posted", "invoice_payment", invoice.id)
    payment.transaction_id = transaction.id
    paid = sum(Decimal(p.amount or 0) for p in invoice.payments) + amount
    invoice.payment_status = "paid" if paid >= Decimal(invoice.total_amount or 0) else "partial"
    db.session.flush()
    log_action("create", "InvoicePayment", payment.id, invoice.invoice_number)
    db.session.commit()
    flash("Invoice payment recorded.", "success")
    return redirect(url_for("invoices.index"))
