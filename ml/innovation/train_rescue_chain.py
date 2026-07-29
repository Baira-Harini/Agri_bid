"""
INNOVATION MODULE 5: Smart Unsold Produce Rescue Chain - training script.

Trains a single RandomForestRegressor (with destination as a categorical
feature) predicting the "expected value" of routing unsold produce to each
candidate destination: discount retail, restaurants, food processors, NGOs,
animal feed producers, compost facilities, or biofuel plants. Expected value
blends achievable revenue, logistics cost, and social impact.

At prediction time (see ml/innovation/predict.py), all 7 destinations are
scored for the same crop/quantity/quality/shelf-life and ranked.

Run:
    python ml/innovation/train_rescue_chain.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "rescue_chain.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)

NUMERIC_FEATURES = ["quantity_kg", "quality_score", "shelf_life_hours", "distance_km",
                     "price_per_kg", "eligible", "social_impact_weight"]


def train():
    df = pd.read_csv(DATA_PATH)
    dest_enc = LabelEncoder().fit(df["destination"])

    X = df[NUMERIC_FEATURES].copy()
    X["destination"] = dest_enc.transform(df["destination"])
    y = df["expected_value"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    reg = RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=15, random_state=42)
    reg.fit(X_train, y_train)
    print(f"Rescue chain expected-value R2: {r2_score(y_test, reg.predict(X_test)):.3f}")

    joblib.dump(reg, os.path.join(MODEL_DIR, "rescue_chain_reg.pkl"))
    joblib.dump({"destination": dest_enc, "numeric_features": NUMERIC_FEATURES},
                os.path.join(MODEL_DIR, "rescue_chain_encoders.pkl"))
    print("Saved rescue chain model to ml/innovation/saved_models/")


if __name__ == "__main__":
    train()
