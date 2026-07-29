"""
INNOVATION MODULE 4: Carbon-Friendly Buyer Recommendation Engine - training script.

Trains a RandomForestRegressor that learns how farmers historically balance
profit, carbon footprint, and buyer reliability into one overall preference
score (0-100), so this trade-off doesn't have to be hard-coded as a fixed
weighted sum. Distance -> carbon and distance -> logistics cost are computed
directly (physics/cost formulas), not learned.

Run:
    python ml/innovation/train_buyer_recommendation.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "buyer_recommendation.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["distance_km", "reliability_score", "emission_factor",
            "quantity_kg", "price_offer_ratio", "carbon_kg", "profit"]


def train():
    df = pd.read_csv(DATA_PATH)
    X = df[FEATURES]
    y = df["overall_score"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    reg = RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=15, random_state=42)
    reg.fit(X_train, y_train)
    print(f"Buyer recommendation score R2: {r2_score(y_test, reg.predict(X_test)):.3f}")

    joblib.dump(reg, os.path.join(MODEL_DIR, "buyer_recommendation_reg.pkl"))
    joblib.dump({"features": FEATURES}, os.path.join(MODEL_DIR, "buyer_recommendation_feature_meta.pkl"))
    print("Saved buyer recommendation model to ml/innovation/saved_models/")


if __name__ == "__main__":
    train()
