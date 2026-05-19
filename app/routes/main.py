from datetime import date, timedelta
from decimal import Decimal

from flask import Blueprint, render_template
from flask_login import login_required

from app.accounting import account_balances, profit_and_loss
from app.models import Bill, Invoice

bp = Blueprint("main", __name__)


@bp.route("/")
@login_required
def dashboard():
    today = date.today()
    start = date(today.year, today.month, 1)
    pnl = profit_and_loss(start, today)
    balances = account_balances(end=today)
    cash = sum(b["net"] for b in balances.values() if b["account"].account_type == "Assets" and "bank" in b["account"].name.lower())
    ar = sum(Decimal(inv.total_amount or 0) - sum(Decimal(p.amount or 0) for p in inv.payments) for inv in Invoice.query.filter_by(is_deleted=False).all())
    ap = sum(Decimal(bill.total_amount or 0) - sum(Decimal(p.amount or 0) for p in bill.payments) for bill in Bill.query.filter_by(is_deleted=False).all())
    overdue_invoices = Invoice.query.filter(Invoice.due_date < today, Invoice.payment_status != "paid", Invoice.is_deleted.is_(False)).all()
    overdue_bills = Bill.query.filter(Bill.due_date < today, Bill.payment_status != "paid", Bill.is_deleted.is_(False)).all()
    insights = [
        "The business is profitable this period." if pnl["net_profit"] >= 0 else "The business is running at a loss this period.",
        "Cash flow needs attention." if cash < ap else "Cash at bank covers current payables.",
        f"{len(overdue_invoices)} overdue invoices and {len(overdue_bills)} overdue bills need review.",
    ]
    return render_template(
        "dashboard.html",
        pnl=pnl,
        cash=cash,
        ar=ar,
        ap=ap,
        tax=sum(abs(b["net"]) for b in balances.values() if b["account"].account_type == "Tax Payable"),
        overdue_invoices=overdue_invoices,
        overdue_bills=overdue_bills,
        insights=insights,
        recent_start=today - timedelta(days=30),
    )


@bp.route("/help")
@login_required
def help_page():
    return render_template("help.html")
