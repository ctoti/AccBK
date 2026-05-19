from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import db
from app.audit import log_action
from app.models import Customer, Supplier
from app.security import permission_required

bp = Blueprint("parties", __name__, url_prefix="/parties")


@bp.route("/customers", methods=["GET", "POST"])
@permission_required("manage_sales")
def customers():
    if request.method == "POST":
        customer = Customer(name=request.form["name"], email=request.form.get("email"), phone=request.form.get("phone"), address=request.form.get("address"), tax_number=request.form.get("tax_number"))
        db.session.add(customer)
        db.session.flush()
        log_action("create", "Customer", customer.id, customer.name)
        db.session.commit()
        flash("Customer saved.", "success")
        return redirect(url_for("parties.customers"))
    return render_template("parties/customers.html", customers=Customer.query.filter_by(is_deleted=False).order_by(Customer.name).all())


@bp.route("/suppliers", methods=["GET", "POST"])
@permission_required("manage_purchases")
def suppliers():
    if request.method == "POST":
        supplier = Supplier(name=request.form["name"], email=request.form.get("email"), phone=request.form.get("phone"), address=request.form.get("address"), tax_number=request.form.get("tax_number"))
        db.session.add(supplier)
        db.session.flush()
        log_action("create", "Supplier", supplier.id, supplier.name)
        db.session.commit()
        flash("Supplier saved.", "success")
        return redirect(url_for("parties.suppliers"))
    return render_template("parties/suppliers.html", suppliers=Supplier.query.filter_by(is_deleted=False).order_by(Supplier.name).all())
