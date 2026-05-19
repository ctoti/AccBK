from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.audit import log_action
from app.models import Role, User
from app.security import permission_required

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and user.check_password(request.form["password"]):
            login_user(user)
            log_action("login", "User", user.id)
            db.session.commit()
            return redirect(url_for("main.dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    log_action("logout", "User", current_user.id)
    db.session.commit()
    logout_user()
    return redirect(url_for("auth.login"))


@bp.route("/users", methods=["GET", "POST"])
@permission_required("manage_users")
def users():
    roles = Role.query.order_by(Role.name).all()
    if request.method == "POST":
        user = User(username=request.form["username"], email=request.form.get("email"), role_id=request.form["role_id"])
        user.set_password(request.form["password"])
        db.session.add(user)
        db.session.flush()
        log_action("create", "User", user.id, user.username)
        db.session.commit()
        flash("User created.", "success")
        return redirect(url_for("auth.users"))
    return render_template("auth/users.html", users=User.query.order_by(User.username).all(), roles=roles)
