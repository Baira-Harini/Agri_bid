import os
import joblib
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")

_cache = {}


def _load(name):
    if name not in _cache:
        path = os.path.join(MODEL_DIR, name)
        _cache[name] = joblib.load(path) if os.path.exists(path) else None
    return _cache[name]


def _safe_encode(encoder, value, default=0):
    """Encode a category, falling back to 0 if it wasn't seen during training."""
    try:
        return int(encoder.transform([value])[0])
    except Exception:
        return default


# ---------------------------------------------------------------------------
# MODULE 2: Crop Recommendation
# ---------------------------------------------------------------------------
def predict_crop_recommendation(soil_type, location, season, rainfall, temperature):
    clf = _load("crop_recommender.pkl")
    profit_reg = _load("crop_profit_regressor.pkl")
    demand_reg = _load("crop_demand_regressor.pkl")
    encoders = _load("crop_recommendation_encoders.pkl")

    if not all([clf, profit_reg, demand_reg, encoders]):
        # Fallback: simple rule-based guess if models haven't been trained yet
        return {
            "crop": "Tomato", "expected_profit": 45000.0, "demand_score": 60.0,
            "note": "ML models not found — run `python ml/train_crop_recommendation.py`. Showing a default estimate.",
        }

    row = pd.DataFrame([{
        "soil_type": _safe_encode(encoders["soil_type"], soil_type),
        "location": _safe_encode(encoders["location"], location),
        "season": _safe_encode(encoders["season"], season),
        "rainfall": rainfall,
        "temperature": temperature,
    }])

    crop_idx = clf.predict(row)[0]
    crop_name = encoders["crop"].inverse_transform([crop_idx])[0]
    expected_profit = round(float(profit_reg.predict(row)[0]), 2)
    demand_score = round(float(np.clip(demand_reg.predict(row)[0], 0, 100)), 1)

    # Top-3 crop probabilities for extra context on the results page
    proba = clf.predict_proba(row)[0]
    top3_idx = np.argsort(proba)[::-1][:3]
    top3 = [
        {"crop": encoders["crop"].inverse_transform([i])[0], "confidence": round(float(proba[i]) * 100, 1)}
        for i in top3_idx
    ]

    return {
        "crop": crop_name, "expected_profit": expected_profit,
        "demand_score": demand_score, "top3": top3,
    }


# ---------------------------------------------------------------------------
# MODULE 1: Demand Forecasting
# ---------------------------------------------------------------------------
def predict_demand_forecast(crop_name, region, month=None, historical_price=3000,
                             rainfall_index=50, past_demand_index=50):
    import datetime
    month = month or datetime.datetime.utcnow().month

    reg = _load("demand_forecast_regressor.pkl")
    encoders = _load("demand_forecast_encoders.pkl")

    if not all([reg, encoders]):
        return {
            "crop": crop_name, "region": region, "demand_score": 55.0, "demand_level": "Medium",
            "note": "ML model not found — run `python ml/train_demand_forecast.py`. Showing a default estimate.",
        }

    row = pd.DataFrame([{
        "crop": _safe_encode(encoders["crop"], crop_name),
        "region": _safe_encode(encoders["region"], region),
        "month": month,
        "historical_price": historical_price,
        "rainfall_index": rainfall_index,
        "past_demand_index": past_demand_index,
    }])

    score = round(float(np.clip(reg.predict(row)[0], 0, 100)), 1)
    level = "High" if score >= 70 else ("Medium" if score >= 40 else "Low")

    return {"crop": crop_name, "region": region, "demand_score": score, "demand_level": level}


# ---------------------------------------------------------------------------
# MODULE 3: Market Price Prediction
# ---------------------------------------------------------------------------
def predict_price(crop_name, region, historical_price, month=None, demand_score=50):
    import datetime
    month = month or datetime.datetime.utcnow().month

    reg = _load("price_regressor.pkl")
    encoders = _load("price_prediction_encoders.pkl")

    if not all([reg, encoders]):
        predicted_price = round(historical_price * 1.05, 2)
        return {
            "predicted_price": predicted_price, "trend": "Stable",
            "best_selling_time": "Next 2-3 weeks",
            "note": "ML model not found — run `python ml/train_price_prediction.py`. Showing a default estimate.",
        }

    row = pd.DataFrame([{
        "crop": _safe_encode(encoders["crop"], crop_name),
        "region": _safe_encode(encoders["region"], region),
        "month": month,
        "historical_price": historical_price,
        "demand_score": demand_score,
    }])

    predicted_price = round(float(reg.predict(row)[0]), 2)
    trend = "Rising" if predicted_price > historical_price * 1.03 else (
        "Falling" if predicted_price < historical_price * 0.97 else "Stable"
    )
    best_selling_time = "Within 1-2 weeks" if trend == "Rising" else "Within 4-6 weeks"

    return {"predicted_price": predicted_price, "trend": trend, "best_selling_time": best_selling_time}


# ---------------------------------------------------------------------------
# MODULE 7: Harvest Timing Advisor
# ---------------------------------------------------------------------------
def predict_harvest_timing(crop_name, current_price, region="Telangana"):
    price_result = predict_price(crop_name, region, current_price)
    demand_result = predict_demand_forecast(crop_name, region)

    if price_result["trend"] == "Rising" and demand_result["demand_level"] in ("High", "Medium"):
        advice = "Wait 1-2 weeks — prices are trending up and demand is healthy."
        best_harvest_date = "In 10-14 days"
    elif price_result["trend"] == "Falling":
        advice = "Harvest and sell soon — prices are trending down."
        best_harvest_date = "Within the next 3-5 days"
    else:
        advice = "Market is stable — harvest on your normal schedule."
        best_harvest_date = "Within 7 days"

    expected_profit = round(price_result["predicted_price"] * 0.9, 2)

    return {
        "advice": advice, "best_harvest_date": best_harvest_date,
        "expected_profit": expected_profit,
        "price_trend": price_result["trend"], "demand_level": demand_result["demand_level"],
    }


# ---------------------------------------------------------------------------
# MODULE 8: Quality Verification (OpenCV-based)
# ---------------------------------------------------------------------------
def grade_crop_image(image_path):
    """
    Lightweight, dependency-friendly quality check using classic OpenCV
    image-processing (no external quality dataset needed):
      - sharpness via Laplacian variance (detects blurry/damaged produce photos)
      - color uniformity via HSV channel std-dev (spoiled/uneven produce has
        more color variance than fresh, uniform produce)
      - a defect score combining both signals

    For a production system, replace this with a CNN classifier fine-tuned
    on a labelled Kaggle crop-quality/disease dataset.
    """
    import cv2

    img = cv2.imread(image_path)
    if img is None:
        return {"sharpness_score": 0, "color_uniformity": 0, "defect_score": 100, "grade": "C"}

    img = cv2.resize(img, (400, 400))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    sharpness_score = float(np.clip(laplacian_var / 5.0, 0, 100))

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hue_std = float(np.std(hsv[:, :, 0]))
    color_uniformity = float(np.clip(100 - hue_std * 1.5, 0, 100))

    defect_score = float(np.clip(100 - (0.5 * sharpness_score + 0.5 * color_uniformity), 0, 100))

    if defect_score < 20:
        grade = "A"
    elif defect_score < 45:
        grade = "B"
    else:
        grade = "C"

    return {
        "sharpness_score": round(sharpness_score, 1),
        "color_uniformity": round(color_uniformity, 1),
        "defect_score": round(defect_score, 1),
        "grade": grade,
    }
