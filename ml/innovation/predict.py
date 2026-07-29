"""
Prediction + explainability layer for the 5 AgriBid AI Innovation Modules.

Explainability approach
------------------------
These modules use scikit-learn Random Forests rather than SHAP/LIME (kept
dependency-light for the beginner Windows setup this project targets — SHAP
pulls in extra native build dependencies that caused install pain earlier in
this project). Instead, each prediction is explained with a **feature
deviation × importance** method:

  1. Take the model's global `feature_importances_` (how much each feature
     matters to the model overall).
  2. Compare this specific input's value for each feature against that
     feature's mean/std across the training dataset (a z-score).
  3. Rank features by |z-score| x importance — the features that are both
     important AND unusually high/low for this specific case are what's
     "explaining" this particular prediction.
  4. Turn the top few into a plain-English sentence with direction (higher/
     lower than typical) and the model's importance weight.

This is a legitimate, fully-local explainable-AI technique (a simplified,
model-specific cousin of permutation/occlusion-based explanations) — just
less rigorous than SHAP's game-theoretic guarantees. Swap in the `shap`
library later for production if desired; the `_explain_generic()` function
below is the single place that would need to change.
"""
import os
import json
import joblib
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
DATA_DIR = os.path.join(BASE_DIR, "datasets")

_cache = {}


def _load(name):
    if name not in _cache:
        path = os.path.join(MODEL_DIR, name)
        _cache[name] = joblib.load(path) if os.path.exists(path) else None
    return _cache[name]


def _dataset_stats(csv_name, features):
    key = f"stats::{csv_name}"
    if key not in _cache:
        path = os.path.join(DATA_DIR, csv_name)
        if os.path.exists(path):
            df = pd.read_csv(path)
            _cache[key] = {f: (float(df[f].mean()), float(df[f].std() or 1.0)) for f in features}
        else:
            _cache[key] = {f: (0.0, 1.0) for f in features}
    return _cache[key]


def _explain_generic(model, features, input_row, csv_name, friendly_names=None, top_n=4):
    """Return a list of {factor, value, impact, detail} dicts, most influential first."""
    friendly_names = friendly_names or {}
    importances = getattr(model, "feature_importances_", np.ones(len(features)) / len(features))
    stats = _dataset_stats(csv_name, features)

    scored = []
    for i, f in enumerate(features):
        mean, std = stats[f]
        val = input_row.get(f, mean)
        z = (val - mean) / (std if std else 1.0)
        weight = importances[i] * abs(z)
        direction = "higher than typical" if z > 0.15 else ("lower than typical" if z < -0.15 else "close to typical")
        scored.append({
            "factor": friendly_names.get(f, f.replace("_", " ").title()),
            "value": round(float(val), 3),
            "importance_pct": round(float(importances[i]) * 100, 1),
            "direction": direction,
            "weight": weight,
        })

    scored.sort(key=lambda x: x["weight"], reverse=True)
    top = scored[:top_n]
    for t in top:
        t["detail"] = (
            f"{t['factor']} = {t['value']} ({t['direction']}); "
            f"the model weighs this feature at {t['importance_pct']}% overall importance."
        )
        del t["weight"]
    return top


# ---------------------------------------------------------------------------
# MODULE 1: AI Negotiation Assistant
# ---------------------------------------------------------------------------
NEGOTIATION_FRIENDLY = {
    "asking_ratio": "Asking price vs fair market price",
    "buyer_flexibility": "Buyer's price flexibility",
    "buyer_history_score": "Buyer's past acceptance rate",
    "buyer_order_count": "Buyer's order history",
    "demand_score": "Current crop demand",
    "season_match": "Seasonal alignment",
}


def recommend_negotiation(fair_price, asking_price, buyer_flexibility, buyer_history_score,
                           buyer_order_count, demand_score, season_match):
    clf = _load("negotiation_acceptance_clf.pkl")
    reg = _load("negotiation_walkaway_reg.pkl")
    meta = _load("negotiation_feature_meta.pkl")

    asking_ratio = asking_price / fair_price if fair_price else 1.0

    if not all([clf, reg, meta]):
        return {
            "recommended_price": round(fair_price * 1.02, 2),
            "acceptance_probability": 55.0,
            "counter_offer": round(fair_price * 1.08, 2),
            "strategy": "Models not found — run `python ml/innovation/train_negotiation.py`.",
            "explanation": [],
        }

    accept_row = {
        "asking_ratio": asking_ratio, "buyer_flexibility": buyer_flexibility,
        "buyer_history_score": buyer_history_score, "buyer_order_count": buyer_order_count,
        "demand_score": demand_score, "season_match": season_match,
    }
    accept_df = pd.DataFrame([[accept_row[f] for f in meta["accept_features"]]], columns=meta["accept_features"])
    accept_prob = float(clf.predict_proba(accept_df)[0][1]) * 100

    walkaway_row = {k: v for k, v in accept_row.items() if k != "asking_ratio"}
    walkaway_df = pd.DataFrame([[walkaway_row[f] for f in meta["walkaway_features"]]],
                               columns=meta["walkaway_features"])
    walkaway_ratio = float(reg.predict(walkaway_df)[0])

    recommended_price = round(fair_price * min(walkaway_ratio * 0.97, walkaway_ratio - 0.02), 2)
    counter_offer = round(fair_price * walkaway_ratio, 2)

    if asking_ratio > walkaway_ratio + 0.05:
        strategy = (
            "Your asking price is above this buyer's likely ceiling. Consider opening near the "
            "recommended price, and be ready to justify quality/grade if they push back."
        )
    elif asking_ratio < walkaway_ratio - 0.05:
        strategy = (
            "You're leaving value on the table — this buyer profile can likely go higher. "
            "Open near the counter-offer price and negotiate down only if needed."
        )
    else:
        strategy = "Your asking price is well-calibrated for this buyer. Hold firm, but offer small non-price concessions (delivery timing, quality guarantee) if they hesitate."

    explanation = _explain_generic(
        clf, meta["accept_features"], accept_row, "negotiation.csv",
        friendly_names=NEGOTIATION_FRIENDLY,
    )

    return {
        "recommended_price": recommended_price,
        "acceptance_probability": round(accept_prob, 1),
        "counter_offer": counter_offer,
        "strategy": strategy,
        "explanation": explanation,
    }


# ---------------------------------------------------------------------------
# MODULE 2: AI Auction Success Predictor
# ---------------------------------------------------------------------------
AUCTION_SUCCESS_FRIENDLY = {
    "reserve_ratio": "Reserve price vs fair market price",
    "quantity_kg": "Auction quantity",
    "quality_score": "Crop quality score",
    "demand_score": "Current crop demand",
    "season_match": "Seasonal alignment",
    "buyer_activity": "Active buyer traffic",
    "duration_hours": "Auction duration",
    "has_image": "Listing has a photo",
}
QUALITY_GRADE_SCORE = {"A": 90, "B": 65, "C": 40}


def predict_auction_success(crop_name, quantity_kg, reserve_price, quality_grade, duration_hours,
                             fair_price=3000, demand_score=55, season_match=1, buyer_activity=55,
                             has_image=1):
    clf = _load("auction_success_clf.pkl")
    meta = _load("auction_success_feature_meta.pkl")

    reserve_ratio = reserve_price / fair_price if fair_price else 1.0
    quality_score = QUALITY_GRADE_SCORE.get(quality_grade, 55)

    if not all([clf, meta]):
        return {
            "success_score": 55.0, "recommendations": [], "explanation": [],
            "note": "Model not found — run `python ml/innovation/train_auction_success.py`.",
        }

    row = {
        "reserve_ratio": reserve_ratio, "quantity_kg": quantity_kg, "quality_score": quality_score,
        "demand_score": demand_score, "season_match": season_match, "buyer_activity": buyer_activity,
        "duration_hours": duration_hours, "has_image": has_image,
    }
    df = pd.DataFrame([[row[f] for f in meta["features"]]], columns=meta["features"])
    success_score = round(float(clf.predict_proba(df)[0][1]) * 100, 1)

    recommendations = []
    if reserve_ratio > 1.08:
        recommendations.append("Lower your reserve price closer to the fair market rate to attract more bidders.")
    if not has_image:
        recommendations.append("Add a clear crop photo — listings with images succeed noticeably more often.")
    if quantity_kg > 800:
        recommendations.append("Consider splitting this into smaller lots — very large lots see fewer bidders.")
    if duration_hours < 48:
        recommendations.append("Extend the auction to at least 48 hours to give more buyers a chance to bid.")
    if quality_score < 65:
        recommendations.append("Consider running a Quality Verification check and disclosing the grade to build buyer trust.")
    if not recommendations:
        recommendations.append("This looks like a well-configured auction — no major changes needed.")

    explanation = _explain_generic(
        clf, meta["features"], row, "auction_success.csv",
        friendly_names=AUCTION_SUCCESS_FRIENDLY,
    )

    return {"success_score": success_score, "recommendations": recommendations, "explanation": explanation}


# ---------------------------------------------------------------------------
# MODULE 3: AI Cooperative Group Formation
# ---------------------------------------------------------------------------
COOP_FRIENDLY = {
    "farmer_count": "Number of farmers in group",
    "total_quantity_kg": "Combined quantity",
    "quality_avg": "Average crop quality",
    "demand_score": "Current crop demand",
    "distance_spread": "Geographic spread of the group",
}


def estimate_group_uplift(farmer_count, total_quantity_kg, quality_avg, demand_score, distance_spread):
    reg = _load("cooperative_grouping_reg.pkl")
    meta = _load("cooperative_grouping_feature_meta.pkl")

    if not all([reg, meta]):
        return {"profit_uplift_pct": 8.0, "explanation": [],
                "note": "Model not found — run `python ml/innovation/train_cooperative_grouping.py`."}

    row = {
        "farmer_count": farmer_count, "total_quantity_kg": total_quantity_kg,
        "quality_avg": quality_avg, "demand_score": demand_score, "distance_spread": distance_spread,
    }
    df = pd.DataFrame([[row[f] for f in meta["features"]]], columns=meta["features"])
    uplift = round(float(reg.predict(df)[0]), 1)

    explanation = _explain_generic(reg, meta["features"], row, "cooperative_grouping.csv",
                                    friendly_names=COOP_FRIENDLY)
    return {"profit_uplift_pct": uplift, "explanation": explanation}


# ---------------------------------------------------------------------------
# MODULE 4: Carbon-Friendly Buyer Recommendation Engine
# ---------------------------------------------------------------------------
BUYER_REC_FRIENDLY = {
    "distance_km": "Distance to buyer",
    "reliability_score": "Buyer reliability",
    "emission_factor": "Transport emission factor",
    "quantity_kg": "Shipment quantity",
    "price_offer_ratio": "Buyer's price vs fair market",
    "carbon_kg": "Estimated carbon emitted",
    "profit": "Estimated net profit",
}

VEHICLE_EMISSION_BY_BUYER_TYPE = {
    "wholesaler": 0.22, "retailer": 0.15, "exporter": 0.30, "processor": 0.25, "individual": 0.12,
}


def score_buyer(distance_km, reliability_score, buyer_type, quantity_kg, price_offer_ratio, fair_price=3500):
    reg = _load("buyer_recommendation_reg.pkl")
    meta = _load("buyer_recommendation_feature_meta.pkl")

    emission_factor = VEHICLE_EMISSION_BY_BUYER_TYPE.get(buyer_type, 0.2)
    tons = quantity_kg / 1000
    carbon_kg = round(distance_km * emission_factor * tons, 2)
    logistics_cost = distance_km * 8 * tons
    profit = round(price_offer_ratio * fair_price * tons - logistics_cost, 2)

    if not all([reg, meta]):
        overall_score = 50.0
        explanation = []
    else:
        row = {
            "distance_km": distance_km, "reliability_score": reliability_score,
            "emission_factor": emission_factor, "quantity_kg": quantity_kg,
            "price_offer_ratio": price_offer_ratio, "carbon_kg": carbon_kg, "profit": profit,
        }
        df = pd.DataFrame([[row[f] for f in meta["features"]]], columns=meta["features"])
        overall_score = round(float(np.clip(reg.predict(df)[0], 0, 100)), 1)
        explanation = _explain_generic(reg, meta["features"], row, "buyer_recommendation.csv",
                                        friendly_names=BUYER_REC_FRIENDLY)

    sustainability_score = round(float(np.clip(100 - carbon_kg / 2.5, 0, 100)), 1)

    return {
        "carbon_kg": carbon_kg, "profit": profit, "overall_score": overall_score,
        "sustainability_score": sustainability_score, "explanation": explanation,
    }


# ---------------------------------------------------------------------------
# MODULE 5: Smart Unsold Produce Rescue Chain
# ---------------------------------------------------------------------------
DESTINATIONS = ["discount_retail", "restaurants", "food_processors", "ngo",
                "animal_feed", "compost", "biofuel"]

DESTINATION_PROFILE = {
    "discount_retail":  ((8, 18), 0.3, 24),
    "restaurants":      ((10, 22), 0.35, 12),
    "food_processors":  ((6, 14), 0.4, 48),
    "ngo":              ((0, 3), 0.95, 6),
    "animal_feed":      ((2, 6), 0.55, 72),
    "compost":          ((0, 2), 0.6, 0),
    "biofuel":          ((1, 4), 0.5, 0),
}

DESTINATION_LABELS = {
    "discount_retail": "Discount Retail Sale", "restaurants": "Local Restaurants",
    "food_processors": "Food Processing Units", "ngo": "NGO Donation",
    "animal_feed": "Animal Feed Producers", "compost": "Compost Facility",
    "biofuel": "Biofuel Plant",
}


def recommend_rescue_chain(quantity_kg, quality_score, shelf_life_hours, distance_km=20):
    reg = _load("rescue_chain_reg.pkl")
    encoders = _load("rescue_chain_encoders.pkl")

    results = []
    for dest in DESTINATIONS:
        (lo, hi), social_impact, min_shelf = DESTINATION_PROFILE[dest]
        price_per_kg = round(((lo + hi) / 2) * (0.5 + quality_score / 190), 2)
        eligible = 1 if shelf_life_hours >= min_shelf else 0

        if reg and encoders:
            dest_enc = encoders["destination"]
            try:
                dest_code = int(dest_enc.transform([dest])[0])
            except Exception:
                dest_code = 0
            row = {
                "quantity_kg": quantity_kg, "quality_score": quality_score,
                "shelf_life_hours": shelf_life_hours, "distance_km": distance_km,
                "price_per_kg": price_per_kg, "eligible": eligible,
                "social_impact_weight": social_impact, "destination": dest_code,
            }
            df = pd.DataFrame([[row[f] for f in encoders["numeric_features"] + ["destination"]]],
                               columns=encoders["numeric_features"] + ["destination"])
            expected_value = round(float(reg.predict(df)[0]), 2)
        else:
            expected_value = round(price_per_kg * quantity_kg * (1 if eligible else 0.3), 2)

        results.append({
            "destination": dest, "label": DESTINATION_LABELS[dest],
            "expected_value": expected_value, "price_per_kg": price_per_kg,
            "eligible": bool(eligible), "social_impact_weight": social_impact,
        })

    results.sort(key=lambda r: r["expected_value"], reverse=True)
    best = results[0]
    top_value = max(best["expected_value"], 1)
    for r in results:
        r["width_pct"] = max(round(r["expected_value"] / top_value * 100, 1), 3)

    explanation = [
        {
            "factor": r["label"],
            "detail": (
                f"Expected value ₹{r['expected_value']:.0f} "
                f"(₹{r['price_per_kg']}/kg, social impact weight {r['social_impact_weight']}, "
                f"{'meets' if r['eligible'] else 'below'} shelf-life requirement)."
            ),
        }
        for r in results
    ]

    return {
        "recommended_destination": best["destination"],
        "recommended_label": best["label"],
        "ranked_destinations": results,
        "explanation": explanation,
    }
