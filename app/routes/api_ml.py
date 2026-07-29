from flask import Blueprint, request, jsonify
from flask_login import login_required

from ml.predict import (
    predict_crop_recommendation, predict_demand_forecast,
    predict_price, predict_harvest_timing
)

api_ml_bp = Blueprint("api_ml", __name__)


@api_ml_bp.route("/crop-recommendation", methods=["POST"])
@login_required
def crop_recommendation():
    data = request.get_json(force=True)
    result = predict_crop_recommendation(
        data.get("soil_type"), data.get("location"), data.get("season"),
        float(data.get("rainfall", 0)), float(data.get("temperature", 0)),
    )
    return jsonify(result)


@api_ml_bp.route("/demand-forecast", methods=["POST"])
@login_required
def demand_forecast():
    data = request.get_json(force=True)
    result = predict_demand_forecast(data.get("crop_name"), data.get("region"))
    return jsonify(result)


@api_ml_bp.route("/price-prediction", methods=["POST"])
@login_required
def price_prediction():
    data = request.get_json(force=True)
    result = predict_price(data.get("crop_name"), data.get("region"), float(data.get("historical_price", 0)))
    return jsonify(result)


@api_ml_bp.route("/harvest-timing", methods=["POST"])
@login_required
def harvest_timing():
    data = request.get_json(force=True)
    result = predict_harvest_timing(data.get("crop_name"), float(data.get("current_price", 0)))
    return jsonify(result)
