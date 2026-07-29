import os
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user

from app.extensions import db
from app.decorators import role_required
from app.models import Auction, Bid, Farmer, Buyer, Order, Transaction, ReputationScore

auction_bp = Blueprint("auction", __name__)


def _auto_close_expired():
    """Close any auctions whose closing time has passed and record the winning bid."""
    now = datetime.utcnow()
    expired = Auction.query.filter(Auction.status == "open", Auction.closes_at <= now).all()
    for auction in expired:
        top_bid = auction.bids.order_by(Bid.amount.desc()).first()
        auction.status = "closed"
        if top_bid:
            auction.winning_bid_id = top_bid.id
            order = Order(
                buyer_id=top_bid.buyer_id,
                farmer_id=auction.farmer_id,
                crop_id=auction.crop_id,
                source="auction",
                quantity_kg=auction.quantity_kg,
                total_amount=top_bid.amount,
                status="confirmed",
            )
            db.session.add(order)
            db.session.flush()
            db.session.add(Transaction(order_id=order.id, amount=top_bid.amount, status="success"))

            rep = ReputationScore.query.filter_by(farmer_id=auction.farmer_id).first()
            if rep:
                rep.completed_orders = (rep.completed_orders or 0) + 1
    if expired:
        db.session.commit()


@auction_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def create():
    farmer = Farmer.query.filter_by(user_id=current_user.id).first_or_404()
    if request.method == "POST":
        image_path = None
        file = request.files.get("image")
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
            image_path = f"uploads/{filename}"

        duration_hours = int(request.form.get("duration_hours") or 48)
        auction = Auction(
            farmer_id=farmer.id,
            crop_name=request.form.get("crop_name"),
            quantity_kg=float(request.form.get("quantity_kg") or 0),
            minimum_price=float(request.form.get("minimum_price") or 0),
            image_path=image_path,
            closes_at=datetime.utcnow() + timedelta(hours=duration_hours),
        )
        db.session.add(auction)
        db.session.commit()
        flash("Auction created successfully.", "success")
        return redirect(url_for("auction.my_auctions"))

    return render_template("auction/create.html")


@auction_bp.route("/my-auctions")
@login_required
@role_required("farmer")
def my_auctions():
    _auto_close_expired()
    farmer = Farmer.query.filter_by(user_id=current_user.id).first_or_404()
    auctions = Auction.query.filter_by(farmer_id=farmer.id).order_by(Auction.created_at.desc()).all()
    return render_template("auction/my_auctions.html", auctions=auctions)


@auction_bp.route("/browse")
@login_required
@role_required("buyer")
def browse():
    _auto_close_expired()
    auctions = Auction.query.filter_by(status="open").order_by(Auction.closes_at.asc()).all()
    return render_template("auction/browse.html", auctions=auctions)


@auction_bp.route("/<int:auction_id>")
@login_required
def detail(auction_id):
    _auto_close_expired()
    auction = Auction.query.get_or_404(auction_id)
    bid_history = auction.bids.order_by(Bid.amount.desc()).all()
    return render_template("auction/detail.html", auction=auction, bid_history=bid_history)


@auction_bp.route("/<int:auction_id>/bid", methods=["POST"])
@login_required
@role_required("buyer")
def place_bid(auction_id):
    _auto_close_expired()
    auction = Auction.query.get_or_404(auction_id)
    buyer = Buyer.query.filter_by(user_id=current_user.id).first_or_404()

    if auction.status != "open":
        flash("This auction is closed.", "warning")
        return redirect(url_for("auction.detail", auction_id=auction_id))

    amount = float(request.form.get("amount") or 0)
    highest = auction.highest_bid
    min_required = highest.amount if highest else auction.minimum_price

    if amount <= min_required:
        flash(f"Bid must be higher than ₹{min_required:.2f}.", "danger")
    else:
        db.session.add(Bid(auction_id=auction.id, buyer_id=buyer.id, amount=amount))
        db.session.commit()
        flash("Bid placed successfully!", "success")

    return redirect(url_for("auction.detail", auction_id=auction_id))
