from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.accounting import account_balances, parse_date
from app.audit import log_action
from app.models import Account, TaxPeriod, TaxRate, TaxReturn, Transaction
from app.security import permission_required

bp = Blueprint("tax", __name__, url_prefix="/tax")


@bp.route("/", methods=["GET", "POST"])
@permission_required("manage_tax")
def setup():
    accounts = Account.query.filter(Account.account_type.in_(["Tax Payable", "Tax Receivable"]), Account.is_deleted.is_(False)).order_by(Account.code).all()
    if request.method == "POST":
        rate = TaxRate(name=request.form["name"], rate=Decimal(request.form["rate"]), sales_tax_account_id=request.form.get("sales_tax_account_id") or None, purchase_tax_account_id=request.form.get("purchase_tax_account_id") or None)
        db.session.add(rate)
        db.session.flush()
        log_action("create", "TaxRate", rate.id, rate.name)
        db.session.commit()
        flash("Tax rate saved.", "success")
        return redirect(url_for("tax.setup"))
    return render_template("tax/setup.html", tax_rates=TaxRate.query.filter_by(is_deleted=False).all(), accounts=accounts)


@bp.route("/periods", methods=["GET", "POST"])
@permission_required("manage_tax")
def periods():
    if request.method == "POST":
        period = TaxPeriod(name=request.form["name"], start_date=parse_date(request.form["start_date"]), end_date=parse_date(request.form["end_date"]))
        db.session.add(period)
        db.session.flush()
        log_action("create", "TaxPeriod", period.id, period.name)
        db.session.commit()
        flash("Tax period saved.", "success")
        return redirect(url_for("tax.periods"))
    return render_template("tax/periods.html", periods=TaxPeriod.query.order_by(TaxPeriod.start_date.desc()).all())


@bp.route("/returns/<int:period_id>", methods=["GET", "POST"])
@permission_required("manage_tax")
def tax_return(period_id):
    period = TaxPeriod.query.get_or_404(period_id)
    balances = account_balances(period.start_date, period.end_date)
    tax_collected = sum(abs(b["net"]) for b in balances.values() if b["account"].account_type == "Tax Payable")
    tax_paid = sum(abs(b["net"]) for b in balances.values() if b["account"].account_type == "Tax Receivable")
    net_tax = tax_collected - tax_paid
    if request.method == "POST":
        tax_return = TaxReturn(tax_period_id=period.id, tax_collected=tax_collected, tax_paid=tax_paid, net_tax_payable=net_tax, prepared_by_id=current_user.id)
        db.session.add(tax_return)
        db.session.flush()
        log_action("create", "TaxReturn", tax_return.id, period.name)
        db.session.commit()
        flash("Tax return worksheet saved.", "success")
        return redirect(url_for("tax.periods"))
    transactions = Transaction.query.filter(Transaction.date >= period.start_date, Transaction.date <= period.end_date, Transaction.status == "posted", Transaction.tax_component != 0).all()
    return render_template("tax/return.html", period=period, tax_collected=tax_collected, tax_paid=tax_paid, net_tax=net_tax, transactions=transactions)
