from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user

from app.extensions import db
from app.decorators import role_required
from app.models import Crop, WasteRescue, Buyer, Order, Transaction, ReputationScore

marketplace_bp = Blueprint("marketplace", __name__)


@marketplace_bp.route("/")
@login_required
def listing():
    crops = Crop.query.order_by(Crop.created_at.desc()).all()
    return render_template("marketplace/listing.html", crops=crops)


@marketplace_bp.route("/waste-rescue")
@login_required
def waste_rescue_market():
    items = WasteRescue.query.filter_by(status="available").order_by(WasteRescue.created_at.desc()).all()
    return render_template("marketplace/waste_rescue.html", items=items)


@marketplace_bp.route("/cart/add/<int:crop_id>", methods=["POST"])
@login_required
@role_required("buyer")
def add_to_cart(crop_id):
    cart = session.get("cart", {})
    qty = float(request.form.get("quantity_kg") or 1)
    cart[str(crop_id)] = cart.get(str(crop_id), 0) + qty
    session["cart"] = cart
    flash("Added to cart.", "success")
    return redirect(url_for("marketplace.listing"))


@marketplace_bp.route("/cart")
@login_required
@role_required("buyer")
def cart():
    cart = session.get("cart", {})
    items = []
    total = 0
    for crop_id, qty in cart.items():
        crop = Crop.query.get(int(crop_id))
        if crop:
            price_per_kg = 40  # demo flat rate; real system would price per crop/market
            line_total = price_per_kg * qty
            total += line_total
            items.append({"crop": crop, "quantity_kg": qty, "line_total": line_total, "price_per_kg": price_per_kg})
    return render_template("marketplace/cart.html", items=items, total=total)


@marketplace_bp.route("/cart/checkout", methods=["POST"])
@login_required
@role_required("buyer")
def checkout():
    cart = session.get("cart", {})
    buyer = Buyer.query.filter_by(user_id=current_user.id).first_or_404()

    for crop_id, qty in cart.items():
        crop = Crop.query.get(int(crop_id))
        if not crop:
            continue
        price_per_kg = 40
        total_amount = price_per_kg * qty
        order = Order(
            buyer_id=buyer.id, farmer_id=crop.farmer_id, crop_id=crop.id,
            source="marketplace", quantity_kg=qty, total_amount=total_amount, status="confirmed",
        )
        db.session.add(order)
        db.session.flush()
        db.session.add(Transaction(order_id=order.id, amount=total_amount, status="success"))

        rep = ReputationScore.query.filter_by(farmer_id=crop.farmer_id).first()
        if rep:
            rep.completed_orders = (rep.completed_orders or 0) + 1

    db.session.commit()
    session["cart"] = {}
    flash("Order placed successfully (demo payment).", "success")
    return redirect(url_for("buyer.dashboard"))


@marketplace_bp.route("/waste-rescue/<int:item_id>/claim", methods=["POST"])
@login_required
@role_required("buyer")
def claim_waste(item_id):
    item = WasteRescue.query.get_or_404(item_id)
    buyer = Buyer.query.filter_by(user_id=current_user.id).first_or_404()

    if item.status != "available":
        flash("This listing is no longer available.", "warning")
        return redirect(url_for("marketplace.waste_rescue_market"))

    total_amount = item.discount_price * item.quantity_kg
    order = Order(
        buyer_id=buyer.id, farmer_id=item.farmer_id, source="waste_rescue",
        quantity_kg=item.quantity_kg, total_amount=total_amount, status="confirmed",
    )
    db.session.add(order)
    db.session.flush()
    db.session.add(Transaction(order_id=order.id, amount=total_amount, status="success"))
    item.status = "claimed"
    db.session.commit()

    flash("Claimed successfully!", "success")
    return redirect(url_for("marketplace.waste_rescue_market"))
