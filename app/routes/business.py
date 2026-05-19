from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app import db
from app.accounting import parse_date
from app.audit import log_action
from app.models import BusinessProfile
from app.security import permission_required

bp = Blueprint("business", __name__, url_prefix="/business")


@bp.route("/", methods=["GET", "POST"])
@permission_required("manage_business")
def profile():
    profile = BusinessProfile.query.first()
    if request.method == "POST":
        if not profile:
            profile = BusinessProfile(business_name=request.form["business_name"])
            db.session.add(profile)
        profile.business_name = request.form["business_name"]
        profile.trading_name = request.form.get("trading_name")
        profile.tax_identification_number = request.form.get("tax_identification_number")
        profile.registration_number = request.form.get("registration_number")
        profile.address = request.form.get("address")
        profile.contact_details = request.form.get("contact_details")
        profile.bank_account_details = request.form.get("bank_account_details")
        profile.financial_year_start = parse_date(request.form.get("financial_year_start"))
        profile.financial_year_end = parse_date(request.form.get("financial_year_end"))
        profile.tax_period_settings = request.form.get("tax_period_settings")
        profile.business_type = request.form.get("business_type")
        db.session.flush()
        log_action("update", "BusinessProfile", profile.id)
        db.session.commit()
        flash("Business profile saved.", "success")
        return redirect(url_for("business.profile"))
    return render_template("business/profile.html", profile=profile)
