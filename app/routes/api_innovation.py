from flask import Blueprint, request, jsonify
from flask_login import login_required

from ml.innovation.predict import (
    recommend_negotiation, predict_auction_success, estimate_group_uplift,
    score_buyer, recommend_rescue_chain,
)

api_innovation_bp = Blueprint("api_innovation", __name__)


@api_innovation_bp.route("/negotiation", methods=["POST"])
@login_required
def negotiation():
    d = request.get_json(force=True)
    result = recommend_negotiation(
        fair_price=float(d.get("fair_price", 0)), asking_price=float(d.get("asking_price", 0)),
        buyer_flexibility=float(d.get("buyer_flexibility", 0.5)),
        buyer_history_score=float(d.get("buyer_history_score", 0.5)),
        buyer_order_count=int(d.get("buyer_order_count", 0)),
        demand_score=float(d.get("demand_score", 50)), season_match=int(d.get("season_match", 1)),
    )
    return jsonify(result)


@api_innovation_bp.route("/auction-success", methods=["POST"])
@login_required
def auction_success():
    d = request.get_json(force=True)
    result = predict_auction_success(
        crop_name=d.get("crop_name", ""), quantity_kg=float(d.get("quantity_kg", 0)),
        reserve_price=float(d.get("reserve_price", 0)), quality_grade=d.get("quality_grade", "B"),
        duration_hours=int(d.get("duration_hours", 48)), fair_price=float(d.get("fair_price", 3000)),
        demand_score=float(d.get("demand_score", 55)), season_match=int(d.get("season_match", 1)),
        buyer_activity=float(d.get("buyer_activity", 55)), has_image=int(d.get("has_image", 1)),
    )
    return jsonify(result)


@api_innovation_bp.route("/cooperative-groups", methods=["POST"])
@login_required
def cooperative_groups():
    d = request.get_json(force=True)
    result = estimate_group_uplift(
        farmer_count=int(d.get("farmer_count", 2)), total_quantity_kg=float(d.get("total_quantity_kg", 0)),
        quality_avg=float(d.get("quality_avg", 65)), demand_score=float(d.get("demand_score", 50)),
        distance_spread=float(d.get("distance_spread", 0.3)),
    )
    return jsonify(result)


@api_innovation_bp.route("/buyer-recommendation", methods=["POST"])
@login_required
def buyer_recommendation():
    d = request.get_json(force=True)
    result = score_buyer(
        distance_km=float(d.get("distance_km", 20)), reliability_score=float(d.get("reliability_score", 70)),
        buyer_type=d.get("buyer_type", "wholesaler"), quantity_kg=float(d.get("quantity_kg", 100)),
        price_offer_ratio=float(d.get("price_offer_ratio", 1.0)),
    )
    return jsonify(result)


@api_innovation_bp.route("/rescue-chain", methods=["POST"])
@login_required
def rescue_chain():
    d = request.get_json(force=True)
    result = recommend_rescue_chain(
        quantity_kg=float(d.get("quantity_kg", 0)), quality_score=float(d.get("quality_score", 60)),
        shelf_life_hours=float(d.get("shelf_life_hours", 24)), distance_km=float(d.get("distance_km", 20)),
    )
    return jsonify(result)
