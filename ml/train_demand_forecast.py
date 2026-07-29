"""
MODULE 1: AI Demand Forecasting - training script.

Trains a RandomForestRegressor to predict a 0-100 demand score for a given
crop/region/month, which is then bucketed into High / Medium / Low.

Run:
    python ml/train_demand_forecast.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "demand_forecast.csv")
MODEL_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODEL_DIR, exist_ok=True)


def train():
    df = pd.read_csv(DATA_PATH)

    crop_enc = LabelEncoder().fit(df["crop"])
    region_enc = LabelEncoder().fit(df["region"])

    X = pd.DataFrame({
        "crop": crop_enc.transform(df["crop"]),
        "region": region_enc.transform(df["region"]),
        "month": df["month"],
        "historical_price": df["historical_price"],
        "rainfall_index": df["rainfall_index"],
        "past_demand_index": df["past_demand_index"],
    })
    y = df["demand_score"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    reg = RandomForestRegressor(n_estimators=100, max_depth=10, min_samples_leaf=5, random_state=42)
    reg.fit(X_train, y_train)
    print(f"Demand forecast R2: {r2_score(y_test, reg.predict(X_test)):.3f}")

    joblib.dump(reg, os.path.join(MODEL_DIR, "demand_forecast_regressor.pkl"), compress=3)
    joblib.dump({"crop": crop_enc, "region": region_enc},
                os.path.join(MODEL_DIR, "demand_forecast_encoders.pkl"))
    print("Saved demand forecasting model to ml/saved_models/")


if __name__ == "__main__":
    train()
