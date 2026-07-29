import json
import hashlib
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.decorators import role_required
from app.models import (
    Farmer, Buyer, Crop, Bid, Order, Auction, WasteRescue, QualityReport,
    NegotiationRecommendation, AuctionSuccessPrediction, CooperativeGroupSuggestion,
    BuyerRecommendation, RescueChainRecommendation,
)
from ml.predict import predict_demand_forecast
from ml.innovation.predict import (
    recommend_negotiation, predict_auction_success, estimate_group_uplift,
    score_buyer, recommend_rescue_chain,
)

innovation_bp = Blueprint("innovation", __name__)


def _farmer():
    return Farmer.query.filter_by(user_id=current_user.id).first_or_404()


def _stable_fraction(*parts):
    """Deterministic pseudo-random value in [0, 1) derived from the given strings.
    Used to turn real (but otherwise un-geocoded) location/text fields into
    consistent demo distance/behavior figures without calling an external
    geocoding API."""
    h = hashlib.sha256("::".join(str(p) for p in parts).encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


# ---------------------------------------------------------------------------
# MODULE 1: AI Negotiation Assistant
# ---------------------------------------------------------------------------
@innovation_bp.route("/negotiation", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def negotiation():
    farmer = _farmer()
    buyers = Buyer.query.all()
    result = None

    if request.method == "POST":
        buyer_id = int(request.form.get("buyer_id"))
        buyer = Buyer.query.get_or_404(buyer_id)
        crop_name = request.form.get("crop_name")
        quantity_kg = float(request.form.get("quantity_kg") or 0)
        fair_price = float(request.form.get("fair_price") or 0)
        asking_price = float(request.form.get("asking_price") or 0)
        season_match = 1 if request.form.get("season_match") == "yes" else 0

        # Derive buyer behavior signals from real platform data where possible
        buyer_orders = Order.query.filter_by(buyer_id=buyer.id).all()
        buyer_order_count = len(buyer_orders)
        completed = sum(1 for o in buyer_orders if o.status in ("confirmed", "delivered"))
        buyer_history_score = (completed / buyer_order_count) if buyer_order_count else 0.5

        buyer_bids = Bid.query.filter_by(buyer_id=buyer.id).all()
        if buyer_bids:
            ratios = []
            for b in buyer_bids:
                auction = Auction.query.get(b.auction_id)
                if auction and auction.minimum_price:
                    ratios.append(b.amount / auction.minimum_price)
            buyer_flexibility = min(max((sum(ratios) / len(ratios) - 1) if ratios else 0.5, 0), 1)
        else:
            buyer_flexibility = 0.5

        demand = predict_demand_forecast(crop_name, farmer.state or "Telangana")
        demand_score = demand["demand_score"]

        result = recommend_negotiation(
            fair_price=fair_price, asking_price=asking_price,
            buyer_flexibility=buyer_flexibility, buyer_history_score=buyer_history_score,
            buyer_order_count=buyer_order_count, demand_score=demand_score, season_match=season_match,
        )

        rec = NegotiationRecommendation(
            farmer_id=farmer.id, buyer_id=buyer.id, crop_name=crop_name, quantity_kg=quantity_kg,
            farmer_asking_price=asking_price, recommended_price=result["recommended_price"],
            acceptance_probability=result["acceptance_probability"], strategy=result["strategy"],
            counter_offer=result["counter_offer"], explanation_json=json.dumps(result["explanation"]),
        )
        db.session.add(rec)
        db.session.commit()
        result["buyer"] = buyer

    return render_template("innovation/negotiation.html", buyers=buyers, result=result)


# ---------------------------------------------------------------------------
# MODULE 2: AI Auction Success Predictor
# ---------------------------------------------------------------------------
@innovation_bp.route("/auction-success", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def auction_success():
    farmer = _farmer()
    result = None

    if request.method == "POST":
        crop_name = request.form.get("crop_name")
        quantity_kg = float(request.form.get("quantity_kg") or 0)
        reserve_price = float(request.form.get("reserve_price") or 0)
        quality_grade = request.form.get("quality_grade", "B")
        duration_hours = int(request.form.get("duration_hours") or 48)
        has_image = 1 if request.form.get("has_image") == "yes" else 0

        demand = predict_demand_forecast(crop_name, farmer.state or "Telangana")
        demand_score = demand["demand_score"]

        # Buyer activity proxy: bids placed platform-wide in the last 30 days, scaled 0-100
        recent_bid_count = Bid.query.count()
        buyer_activity = min(recent_bid_count * 5, 100)

        result = predict_auction_success(
            crop_name=crop_name, quantity_kg=quantity_kg, reserve_price=reserve_price,
            quality_grade=quality_grade, duration_hours=duration_hours,
            fair_price=max(reserve_price / 0.95, 1), demand_score=demand_score,
            season_match=1, buyer_activity=buyer_activity, has_image=has_image,
        )

        pred = AuctionSuccessPrediction(
            farmer_id=farmer.id, crop_name=crop_name, quantity_kg=quantity_kg,
            reserve_price=reserve_price, quality_grade=quality_grade, duration_hours=duration_hours,
            success_score=result["success_score"], recommendations_json=json.dumps(result["recommendations"]),
            explanation_json=json.dumps(result["explanation"]),
        )
        db.session.add(pred)
        db.session.commit()

    return render_template("innovation/auction_success.html", result=result)


# ---------------------------------------------------------------------------
# MODULE 3: AI Cooperative Group Formation
# ---------------------------------------------------------------------------
@innovation_bp.route("/cooperative-groups")
@login_required
@role_required("farmer")
def cooperative_groups():
    farmer = _farmer()
    my_crops = Crop.query.filter_by(farmer_id=farmer.id).all()
    suggestions = []

    for crop in my_crops:
        peers = (
            db.session.query(Farmer)
            .join(Crop, Crop.farmer_id == Farmer.id)
            .filter(Crop.name == crop.name, Farmer.state == farmer.state)
            .distinct().all()
        )
        if len(peers) < 2:
            continue

        peer_ids = [p.id for p in peers]
        total_quantity = sum(
            c.quantity_kg for c in Crop.query.filter(Crop.farmer_id.in_(peer_ids), Crop.name == crop.name).all()
        )
        quality_reports = (
            QualityReport.query.join(Crop, QualityReport.crop_id == Crop.id)
            .filter(Crop.farmer_id.in_(peer_ids), Crop.name == crop.name).all()
        )
        grade_map = {"A": 90, "B": 65, "C": 40}
        quality_avg = (
            sum(grade_map.get(q.grade, 65) for q in quality_reports) / len(quality_reports)
            if quality_reports else 65
        )

        demand = predict_demand_forecast(crop.name, farmer.state or "Telangana")
        villages = {p.village for p in peers if p.village}
        distance_spread = 0.15 if len(villages) <= 1 else (0.45 if len(villages) <= 3 else 0.7)

        uplift_result = estimate_group_uplift(
            farmer_count=len(peers), total_quantity_kg=total_quantity,
            quality_avg=quality_avg, demand_score=demand["demand_score"], distance_spread=distance_spread,
        )

        reasoning = (
            f"{len(peers)} farmers in {farmer.state} are growing {crop.name} "
            f"(combined {total_quantity:.0f} kg). Selling collectively is estimated to increase "
            f"revenue by {uplift_result['profit_uplift_pct']}% through stronger bargaining power and larger order sizes."
        )

        existing = CooperativeGroupSuggestion.query.filter_by(
            crop_name=crop.name, region=farmer.state or ""
        ).order_by(CooperativeGroupSuggestion.created_at.desc()).first()
        if not existing:
            suggestion = CooperativeGroupSuggestion(
                crop_name=crop.name, region=farmer.state or "",
                farmer_ids_csv=",".join(str(i) for i in peer_ids),
                farmer_count=len(peers), total_quantity_kg=total_quantity,
                estimated_profit_uplift_pct=uplift_result["profit_uplift_pct"],
                reasoning=reasoning, explanation_json=json.dumps(uplift_result["explanation"]),
            )
            db.session.add(suggestion)
            db.session.commit()

        suggestions.append({
            "crop_name": crop.name, "farmer_count": len(peers), "total_quantity_kg": total_quantity,
            "profit_uplift_pct": uplift_result["profit_uplift_pct"], "reasoning": reasoning,
            "explanation": uplift_result["explanation"],
        })

    return render_template("innovation/cooperative_groups.html", suggestions=suggestions)


# ---------------------------------------------------------------------------
# MODULE 4: Carbon-Friendly Buyer Recommendation Engine
# ---------------------------------------------------------------------------
@innovation_bp.route("/buyer-recommendations", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def buyer_recommendations():
    farmer = _farmer()
    results = None

    if request.method == "POST":
        crop_name = request.form.get("crop_name")
        quantity_kg = float(request.form.get("quantity_kg") or 0)

        buyers = Buyer.query.all()
        results = []
        for buyer in buyers:
            distance_km = round(20 + _stable_fraction(farmer.village, farmer.state, buyer.location) * 400, 1)

            buyer_orders = Order.query.filter_by(buyer_id=buyer.id).all()
            if buyer_orders:
                completed = sum(1 for o in buyer_orders if o.status in ("confirmed", "delivered"))
                reliability_score = round(40 + (completed / len(buyer_orders)) * 60, 1)
            else:
                reliability_score = round(50 + _stable_fraction(buyer.id, "reliability") * 30, 1)

            price_offer_ratio = round(0.9 + _stable_fraction(buyer.id, crop_name) * 0.25, 3)

            scored = score_buyer(
                distance_km=distance_km, reliability_score=reliability_score,
                buyer_type=buyer.buyer_type, quantity_kg=quantity_kg, price_offer_ratio=price_offer_ratio,
            )
            results.append({"buyer": buyer, "distance_km": distance_km,
                             "reliability_score": reliability_score, **scored})

        results.sort(key=lambda r: r["overall_score"], reverse=True)

        for r in results[:5]:
            db.session.add(BuyerRecommendation(
                farmer_id=farmer.id, buyer_id=r["buyer"].id, crop_name=crop_name, quantity_kg=quantity_kg,
                distance_km=r["distance_km"], estimated_carbon_kg=r["carbon_kg"], estimated_profit=r["profit"],
                sustainability_score=r["sustainability_score"], overall_score=r["overall_score"],
                explanation_json=json.dumps(r["explanation"]),
            ))
        db.session.commit()

    return render_template("innovation/buyer_recommendations.html", results=results)


# ---------------------------------------------------------------------------
# MODULE 5: Smart Unsold Produce Rescue Chain
# ---------------------------------------------------------------------------
@innovation_bp.route("/rescue-chain", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def rescue_chain():
    farmer = _farmer()
    my_waste_items = WasteRescue.query.filter_by(farmer_id=farmer.id).order_by(WasteRescue.created_at.desc()).all()
    result = None

    if request.method == "POST":
        waste_rescue_id = request.form.get("waste_rescue_id") or None
        crop_name = request.form.get("crop_name")
        quantity_kg = float(request.form.get("quantity_kg") or 0)
        quality_score = float(request.form.get("quality_score") or 60)
        shelf_life_hours = float(request.form.get("shelf_life_hours") or 24)
        distance_km = float(request.form.get("distance_km") or 20)

        result = recommend_rescue_chain(
            quantity_kg=quantity_kg, quality_score=quality_score,
            shelf_life_hours=shelf_life_hours, distance_km=distance_km,
        )

        rec = RescueChainRecommendation(
            farmer_id=farmer.id, waste_rescue_id=int(waste_rescue_id) if waste_rescue_id else None,
            crop_name=crop_name, quantity_kg=quantity_kg, quality_grade=request.form.get("quality_grade"),
            recommended_destination=result["recommended_destination"],
            destination_scores_json=json.dumps(result["ranked_destinations"]),
            explanation_json=json.dumps(result["explanation"]),
        )
        db.session.add(rec)
        db.session.commit()

    return render_template("innovation/rescue_chain.html", items=my_waste_items, result=result)
