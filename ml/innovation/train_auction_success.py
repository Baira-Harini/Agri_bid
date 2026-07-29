"""
INNOVATION MODULE 2: AI Auction Success Predictor - training script.

Trains a RandomForestClassifier predicting whether a draft auction will
close successfully (attract a winning bid), given its reserve price,
quantity, quality, demand context, and listing quality (image, duration).

Run:
    python ml/innovation/train_auction_success.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "auction_success.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["reserve_ratio", "quantity_kg", "quality_score", "demand_score",
            "season_match", "buyer_activity", "duration_hours", "has_image"]


def train():
    df = pd.read_csv(DATA_PATH)
    X = df[FEATURES]
    y = df["success"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    clf = RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_leaf=15, random_state=42)
    clf.fit(X_train, y_train)

    preds = clf.predict(X_test)
    proba = clf.predict_proba(X_test)[:, 1]
    print(f"Auction success classifier accuracy: {accuracy_score(y_test, preds):.3f}")
    print(f"Auction success classifier ROC-AUC: {roc_auc_score(y_test, proba):.3f}")

    joblib.dump(clf, os.path.join(MODEL_DIR, "auction_success_clf.pkl"))
    joblib.dump({"features": FEATURES}, os.path.join(MODEL_DIR, "auction_success_feature_meta.pkl"))
    print("Saved auction success model to ml/innovation/saved_models/")


if __name__ == "__main__":
    train()
