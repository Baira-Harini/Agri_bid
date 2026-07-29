from flask import Blueprint, render_template, request
from flask_login import login_required, current_user

from app.decorators import role_required
from app.models import Buyer, Bid, Order, Auction

buyer_bp = Blueprint("buyer", __name__)


def _buyer():
    return Buyer.query.filter_by(user_id=current_user.id).first_or_404()


@buyer_bp.route("/dashboard")
@login_required
@role_required("buyer")
def dashboard():
    buyer = _buyer()
    my_bids = Bid.query.filter_by(buyer_id=buyer.id).order_by(Bid.created_at.desc()).limit(10).all()
    active_bid_auction_ids = {b.auction_id for b in my_bids}
    won_auctions = Auction.query.filter(
        Auction.winning_bid_id.in_([b.id for b in my_bids]) if my_bids else False
    ).all()
    purchases = Order.query.filter_by(buyer_id=buyer.id).order_by(Order.created_at.desc()).all()
    total_spent = sum(o.total_amount for o in purchases if o.status in ("confirmed", "delivered"))

    return render_template(
        "buyer/dashboard.html",
        buyer=buyer,
        my_bids=my_bids,
        won_auctions=won_auctions,
        purchases=purchases,
        total_spent=total_spent,
    )


@buyer_bp.route("/discovery")
@login_required
@role_required("buyer")
def discovery():
    query = Buyer.query
    location = request.args.get("location", "").strip()
    buyer_type = request.args.get("buyer_type", "").strip()

    if location:
        query = query.filter(Buyer.location.ilike(f"%{location}%"))
    if buyer_type:
        query = query.filter_by(buyer_type=buyer_type)

    buyers = query.filter(Buyer.id != _buyer().id).order_by(Buyer.company_name).all()
    return render_template("buyer/discovery.html", buyers=buyers, location=location, buyer_type=buyer_type)
