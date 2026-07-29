"""
INNOVATION MODULE 1: AI Negotiation Assistant - training script.

Trains:
  - RandomForestClassifier -> probability a buyer accepts a given asking price
  - RandomForestRegressor  -> "walk-away ratio" (max price ratio vs fair market
    price a buyer profile would accept) used to recommend an optimal ask

Run:
    python ml/innovation/train_negotiation.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "negotiation.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["asking_ratio", "buyer_flexibility", "buyer_history_score",
            "buyer_order_count", "demand_score", "season_match"]


def train():
    df = pd.read_csv(DATA_PATH)
    X = df[FEATURES]

    X_train, X_test, y_train, y_test = train_test_split(X, df["accepted"], test_size=0.2, random_state=42)
    clf = RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_leaf=15, random_state=42)
    clf.fit(X_train, y_train)
    print(f"Acceptance classifier accuracy: {accuracy_score(y_test, clf.predict(X_test)):.3f}")

    walkaway_features = [f for f in FEATURES if f != "asking_ratio"]
    Xw = df[walkaway_features]
    Xw_train, Xw_test, yw_train, yw_test = train_test_split(
        Xw, df["walkaway_ratio"], test_size=0.2, random_state=42
    )
    reg = RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=15, random_state=42)
    reg.fit(Xw_train, yw_train)
    print(f"Walk-away ratio regressor R2: {r2_score(yw_test, reg.predict(Xw_test)):.3f}")

    joblib.dump(clf, os.path.join(MODEL_DIR, "negotiation_acceptance_clf.pkl"))
    joblib.dump(reg, os.path.join(MODEL_DIR, "negotiation_walkaway_reg.pkl"))
    joblib.dump({"accept_features": FEATURES, "walkaway_features": walkaway_features},
                os.path.join(MODEL_DIR, "negotiation_feature_meta.pkl"))
    print("Saved negotiation models to ml/innovation/saved_models/")


if __name__ == "__main__":
    train()
