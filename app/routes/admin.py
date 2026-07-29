from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.decorators import role_required
from app.models import (
    User, Farmer, Buyer, Auction, Crop, Transaction, Order, DemandForecast
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@login_required
@role_required("admin")
def dashboard():
    total_farmers = Farmer.query.count()
    total_buyers = Buyer.query.count()
    total_auctions = Auction.query.count()
    total_crops = Crop.query.count()
    total_revenue = sum(t.amount for t in Transaction.query.filter_by(status="success").all())

    recent_auctions = Auction.query.order_by(Auction.created_at.desc()).limit(6).all()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(6).all()

    return render_template(
        "admin/dashboard.html",
        total_farmers=total_farmers,
        total_buyers=total_buyers,
        total_auctions=total_auctions,
        total_crops=total_crops,
        total_revenue=total_revenue,
        recent_auctions=recent_auctions,
        recent_orders=recent_orders,
    )


@admin_bp.route("/users")
@login_required
@role_required("admin")
def manage_users():
    farmers = User.query.filter_by(role="farmer").all()
    buyers = User.query.filter_by(role="buyer").all()
    return render_template("admin/manage_users.html", farmers=farmers, buyers=buyers)


@admin_bp.route("/users/<int:user_id>/toggle-block", methods=["POST"])
@login_required
@role_required("admin")
def toggle_block(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == "admin":
        flash("Cannot block another admin.", "warning")
    else:
        user.is_blocked = not user.is_blocked
        db.session.commit()
        state = "blocked" if user.is_blocked else "unblocked"
        flash(f"User {user.email} has been {state}.", "success")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/auctions")
@login_required
@role_required("admin")
def manage_auctions():
    auctions = Auction.query.order_by(Auction.created_at.desc()).all()
    return render_template("admin/manage_auctions.html", auctions=auctions)


@admin_bp.route("/crops")
@login_required
@role_required("admin")
def manage_crops():
    crops = Crop.query.order_by(Crop.created_at.desc()).all()
    return render_template("admin/manage_crops.html", crops=crops)


@admin_bp.route("/transactions")
@login_required
@role_required("admin")
def manage_transactions():
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).all()
    return render_template("admin/manage_transactions.html", transactions=transactions)


@admin_bp.route("/reports")
@login_required
@role_required("admin")
def reports():
    demand_data = DemandForecast.query.order_by(DemandForecast.created_at.desc()).limit(20).all()
    orders = Order.query.all()
    crop_totals = {}
    for o in orders:
        crop = o.crop.name if o.crop else "Unknown"
        crop_totals[crop] = crop_totals.get(crop, 0) + o.total_amount
    return render_template("admin/reports.html", demand_data=demand_data, crop_totals=crop_totals)
