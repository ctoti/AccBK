from flask import Blueprint, render_template, request

from app.accounting import account_balances, balance_sheet, export_rows, general_ledger, profit_and_loss, trial_balance
from app.models import Account, AuditLog, Bill, Invoice, JournalEntry, Reconciliation, Transaction
from app.security import permission_required

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/")
@permission_required("view_reports")
def index():
    return render_template("reports/index.html")


@bp.route("/trial-balance")
@permission_required("view_reports")
def trial_balance_report():
    rows, total_debit, total_credit = trial_balance(request.args.get("start"), request.args.get("end"))
    if request.args.get("format"):
        data = [{"Account": f"{r['account'].code} {r['account'].name}", "Debit": r["debit"], "Credit": r["credit"]} for r in rows]
        return export_rows("trial_balance", data, ["Account", "Debit", "Credit"], request.args["format"])
    return render_template("reports/trial_balance.html", rows=rows, total_debit=total_debit, total_credit=total_credit)


@bp.route("/profit-loss")
@permission_required("view_reports")
def pnl_report():
    report = profit_and_loss(request.args.get("start"), request.args.get("end"))
    if request.args.get("format"):
        data = [{"Section": "Income", "Account": a.name, "Amount": amount} for a, amount in report["income"]]
        data += [{"Section": "Expenses", "Account": a.name, "Amount": amount} for a, amount in report["expenses"]]
        data.append({"Section": "Net", "Account": "Net Profit", "Amount": report["net_profit"]})
        return export_rows("profit_and_loss", data, ["Section", "Account", "Amount"], request.args["format"])
    return render_template("reports/pnl.html", report=report)


@bp.route("/balance-sheet")
@permission_required("view_reports")
def balance_sheet_report():
    groups, totals = balance_sheet(request.args.get("end"))
    if request.args.get("format"):
        data = []
        for section, rows in groups.items():
            data += [{"Section": section, "Account": account.name, "Amount": amount} for account, amount in rows]
        return export_rows("balance_sheet", data, ["Section", "Account", "Amount"], request.args["format"])
    return render_template("reports/balance_sheet.html", groups=groups, totals=totals)


@bp.route("/general-ledger")
@permission_required("view_reports")
def ledger_report():
    rows = general_ledger(request.args.get("start"), request.args.get("end"), request.args.get("account_id"))
    accounts = Account.query.filter_by(is_deleted=False).order_by(Account.code).all()
    if request.args.get("format"):
        data = [{"Date": t.date, "Reference": t.reference, "Account": a.name, "Debit": l.debit, "Credit": l.credit, "Description": t.description} for t, l, a in rows]
        return export_rows("general_ledger", data, ["Date", "Reference", "Account", "Debit", "Credit", "Description"], request.args["format"])
    return render_template("reports/general_ledger.html", rows=rows, accounts=accounts)


@bp.route("/receivables")
@permission_required("view_reports")
def receivables():
    rows = Invoice.query.filter_by(is_deleted=False).all()
    return render_template("reports/receivables.html", invoices=rows)


@bp.route("/payables")
@permission_required("view_reports")
def payables():
    rows = Bill.query.filter_by(is_deleted=False).all()
    return render_template("reports/payables.html", bills=rows)


@bp.route("/audit-trail")
@permission_required("view_reports")
def audit_trail():
    return render_template("reports/audit.html", logs=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(500).all())


@bp.route("/cash-flow")
@permission_required("view_reports")
def cash_flow():
    balances = account_balances(request.args.get("start"), request.args.get("end"))
    rows = [{"Account": b["account"].name, "Cash Movement": b["net"]} for b in balances.values() if b["account"].account_type == "Assets" and ("cash" in b["account"].name.lower() or "bank" in b["account"].name.lower())]
    if request.args.get("format"):
        return export_rows("cash_flow", rows, ["Account", "Cash Movement"], request.args["format"])
    return render_template("reports/simple.html", title="Cash Flow Statement", headers=["Account", "Cash Movement"], rows=rows)


@bp.route("/income")
@permission_required("view_reports")
def income_report():
    report = profit_and_loss(request.args.get("start"), request.args.get("end"))
    rows = [{"Account": account.name, "Amount": amount} for account, amount in report["income"]]
    if request.args.get("format"):
        return export_rows("income_report", rows, ["Account", "Amount"], request.args["format"])
    return render_template("reports/simple.html", title="Income Report", headers=["Account", "Amount"], rows=rows)


@bp.route("/expenses")
@permission_required("view_reports")
def expense_report():
    report = profit_and_loss(request.args.get("start"), request.args.get("end"))
    rows = [{"Account": account.name, "Amount": amount} for account, amount in report["expenses"]]
    if request.args.get("format"):
        return export_rows("expense_report", rows, ["Account", "Amount"], request.args["format"])
    return render_template("reports/simple.html", title="Expense Report", headers=["Account", "Amount"], rows=rows)


@bp.route("/tax-summary")
@permission_required("view_reports")
def tax_summary():
    balances = account_balances(request.args.get("start"), request.args.get("end"))
    rows = [{"Account": b["account"].name, "Amount": abs(b["net"])} for b in balances.values() if b["account"].account_type in {"Tax Payable", "Tax Receivable"}]
    if request.args.get("format"):
        return export_rows("tax_summary", rows, ["Account", "Amount"], request.args["format"])
    return render_template("reports/simple.html", title="Tax Summary Report", headers=["Account", "Amount"], rows=rows)


@bp.route("/bank-reconciliation")
@permission_required("view_reports")
def bank_reconciliation():
    rows = [{"Date": r.statement_date, "Bank": r.bank_account.name, "Statement": r.statement_balance, "System": r.system_balance, "Difference": r.difference, "Status": r.status} for r in Reconciliation.query.order_by(Reconciliation.statement_date.desc()).all()]
    if request.args.get("format"):
        return export_rows("bank_reconciliation", rows, ["Date", "Bank", "Statement", "System", "Difference", "Status"], request.args["format"])
    return render_template("reports/simple.html", title="Bank Reconciliation Report", headers=["Date", "Bank", "Statement", "System", "Difference", "Status"], rows=rows)


@bp.route("/journals")
@permission_required("view_reports")
def journal_report():
    rows = [{"Date": j.date, "Journal": j.journal_number, "Status": j.approval_status, "Description": j.description} for j in JournalEntry.query.filter_by(is_deleted=False).order_by(JournalEntry.date.desc()).all()]
    if request.args.get("format"):
        return export_rows("journal_entries", rows, ["Date", "Journal", "Status", "Description"], request.args["format"])
    return render_template("reports/simple.html", title="Journal Entry Report", headers=["Date", "Journal", "Status", "Description"], rows=rows)
