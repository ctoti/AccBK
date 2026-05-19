from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import db
from app.audit import log_action
from app.models import Account
from app.security import permission_required

bp = Blueprint("accounts", __name__, url_prefix="/accounts")


@bp.route("/", methods=["GET", "POST"])
@permission_required("manage_accounts")
def index():
    if request.method == "POST":
        account = Account(
            code=request.form["code"],
            name=request.form["name"],
            account_type=request.form["account_type"],
            description=request.form.get("description"),
            parent_id=request.form.get("parent_id") or None,
            opening_balance=request.form.get("opening_balance") or 0,
            active=bool(request.form.get("active")),
        )
        db.session.add(account)
        db.session.flush()
        log_action("create", "Account", account.id, account.code)
        db.session.commit()
        flash("Account created.", "success")
        return redirect(url_for("accounts.index"))
    accounts = Account.query.filter_by(is_deleted=False).order_by(Account.code).all()
    return render_template("accounts/index.html", accounts=accounts)
