"""
MODULE 2: AI Crop Recommendation - training script.

Trains:
  - RandomForestClassifier -> recommended crop
  - RandomForestRegressor  -> expected profit
  - RandomForestRegressor  -> demand score

Run:
    python ml/train_crop_recommendation.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "crop_recommendation.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)


def train():
    df = pd.read_csv(DATA_PATH)

    soil_enc = LabelEncoder().fit(df["soil_type"])
    location_enc = LabelEncoder().fit(df["location"])
    season_enc = LabelEncoder().fit(df["season"])
    crop_enc = LabelEncoder().fit(df["crop"])

    X = pd.DataFrame({
        "soil_type": soil_enc.transform(df["soil_type"]),
        "location": location_enc.transform(df["location"]),
        "season": season_enc.transform(df["season"]),
        "rainfall": df["rainfall"],
        "temperature": df["temperature"],
    })

    y_crop = crop_enc.transform(df["crop"])
    y_profit = df["expected_profit"]
    y_demand = df["demand_score"]

    X_train, X_test, yc_train, yc_test = train_test_split(X, y_crop, test_size=0.2, random_state=42)
    clf = RandomForestClassifier(n_estimators=80, max_depth=8, min_samples_leaf=5, random_state=42)
    clf.fit(X_train, yc_train)
    acc = accuracy_score(yc_test, clf.predict(X_test))
    print(f"Crop classifier accuracy: {acc:.3f}")

    _, _, yp_train, yp_test = train_test_split(X, y_profit, test_size=0.2, random_state=42)
    profit_reg = RandomForestRegressor(n_estimators=80, max_depth=8, min_samples_leaf=5, random_state=42)
    profit_reg.fit(X_train, yp_train)
    print(f"Profit regressor R2: {r2_score(yp_test, profit_reg.predict(X_test)):.3f}")

    _, _, yd_train, yd_test = train_test_split(X, y_demand, test_size=0.2, random_state=42)
    demand_reg = RandomForestRegressor(n_estimators=80, max_depth=8, min_samples_leaf=5, random_state=42)
    demand_reg.fit(X_train, yd_train)
    print(f"Demand regressor R2: {r2_score(yd_test, demand_reg.predict(X_test)):.3f}")

    joblib.dump(clf, os.path.join(MODEL_DIR, "crop_recommender.pkl"), compress=3)
    joblib.dump(profit_reg, os.path.join(MODEL_DIR, "crop_profit_regressor.pkl"), compress=3)
    joblib.dump(demand_reg, os.path.join(MODEL_DIR, "crop_demand_regressor.pkl"), compress=3)
    joblib.dump({
        "soil_type": soil_enc, "location": location_enc,
        "season": season_enc, "crop": crop_enc,
    }, os.path.join(MODEL_DIR, "crop_recommendation_encoders.pkl"))

    print("Saved crop recommendation models to ml/saved_models/")


if __name__ == "__main__":
    train()
