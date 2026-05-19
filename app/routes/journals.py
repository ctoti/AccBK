from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.accounting import create_transaction, money, parse_date, validate_balanced
from app.audit import log_action
from app.models import Account, JournalEntry, JournalEntryLine
from app.security import permission_required

bp = Blueprint("journals", __name__, url_prefix="/journals")


@bp.route("/", methods=["GET", "POST"])
@permission_required("record_transactions")
def index():
    accounts = Account.query.filter_by(active=True, is_deleted=False).order_by(Account.code).all()
    if request.method == "POST":
        lines = []
        account_ids = request.form.getlist("account_id")
        debits = request.form.getlist("debit")
        credits = request.form.getlist("credit")
        memos = request.form.getlist("memo")
        for idx, account_id in enumerate(account_ids):
            if account_id:
                lines.append({"account_id": account_id, "debit": debits[idx] or 0, "credit": credits[idx] or 0, "memo": memos[idx]})
        try:
            validate_balanced(lines)
            journal = JournalEntry(
                journal_number=request.form["journal_number"],
                date=parse_date(request.form["date"]),
                description=request.form.get("description"),
                supporting_notes=request.form.get("supporting_notes"),
                approval_status=request.form.get("approval_status", "draft"),
                created_by_id=current_user.id,
            )
            for line in lines:
                journal.lines.append(JournalEntryLine(account_id=line["account_id"], debit=money(line["debit"]), credit=money(line["credit"]), memo=line["memo"]))
            db.session.add(journal)
            if journal.approval_status == "posted":
                transaction = create_transaction(journal.date, journal.journal_number, journal.description, "Journal Entry", lines, current_user.id, "posted", "journal", journal.id)
                journal.transaction_id = transaction.id
                journal.approved_by_id = current_user.id
            db.session.flush()
            log_action("create", "JournalEntry", journal.id, journal.journal_number)
            db.session.commit()
            flash("Journal entry saved.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        return redirect(url_for("journals.index"))
    journals = JournalEntry.query.filter_by(is_deleted=False).order_by(JournalEntry.date.desc()).all()
    return render_template("journals/index.html", journals=journals, accounts=accounts)
