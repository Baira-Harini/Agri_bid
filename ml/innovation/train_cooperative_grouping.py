"""
INNOVATION MODULE 3: AI Cooperative Group Formation - training script.

Trains a RandomForestRegressor predicting the % profit uplift a group of
farmers would gain by selling collectively vs individually, based on group
size, combined quantity, average quality, crop demand, and how geographically
spread out the group is.

Run:
    python ml/innovation/train_cooperative_grouping.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "cooperative_grouping.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["farmer_count", "total_quantity_kg", "quality_avg", "demand_score", "distance_spread"]


def train():
    df = pd.read_csv(DATA_PATH)
    X = df[FEATURES]
    y = df["profit_uplift_pct"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    reg = RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=15, random_state=42)
    reg.fit(X_train, y_train)
    print(f"Cooperative grouping profit-uplift R2: {r2_score(y_test, reg.predict(X_test)):.3f}")

    joblib.dump(reg, os.path.join(MODEL_DIR, "cooperative_grouping_reg.pkl"))
    joblib.dump({"features": FEATURES}, os.path.join(MODEL_DIR, "cooperative_grouping_feature_meta.pkl"))
    print("Saved cooperative grouping model to ml/innovation/saved_models/")


if __name__ == "__main__":
    train()
