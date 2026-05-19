from flask import Blueprint, render_template, request

from app.accounting import profit_and_loss
from app.models import Bill, Invoice
from app.security import permission_required

bp = Blueprint("assistant", __name__, url_prefix="/assistant")


@bp.route("/", methods=["GET", "POST"])
@permission_required("view_reports")
def index():
    answer = None
    if request.method == "POST":
        question = request.form.get("question", "").lower()
        pnl = profit_and_loss()
        if "profit" in question:
            answer = f"Net profit is {pnl['net_profit']}. Income is {pnl['total_income']} and expenses are {pnl['total_expenses']}."
        elif "tax" in question:
            answer = "Use Tax Management > Periods to generate a traceable tax return worksheet from posted transactions."
        elif "overdue" in question or "invoice" in question:
            overdue = Invoice.query.filter(Invoice.payment_status != "paid", Invoice.is_deleted.is_(False)).count()
            answer = f"There are {overdue} unpaid or partially paid invoices."
        elif "bill" in question or "supplier" in question:
            unpaid = Bill.query.filter(Bill.payment_status != "paid", Bill.is_deleted.is_(False)).count()
            answer = f"There are {unpaid} unpaid or partially paid supplier bills."
        else:
            answer = "I can summarize profit, expenses, unpaid invoices, supplier bills, and tax worksheets from posted records. AI suggestions are advisory and cannot change records without user approval."
    return render_template("assistant/index.html", answer=answer)
