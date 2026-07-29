"""
MODULE 3: Market Price Prediction - training script.

Trains a RandomForestRegressor (with an XGBoost fallback path documented
below) to predict the future market price of a crop given region, month,
historical price, and current demand score.

Run:
    python ml/train_price_prediction.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "price_prediction.csv")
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
        "demand_score": df["demand_score"],
    })
    y = df["predicted_price"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # NOTE: XGBoost gives marginally better results on this kind of tabular
    # data; swap in `from xgboost import XGBRegressor` and use it here if you
    # `pip install xgboost` locally. RandomForest is used by default to keep
    # the beginner setup dependency-light and avoid platform build issues.
    reg = RandomForestRegressor(n_estimators=100, max_depth=10, min_samples_leaf=5, random_state=42)
    reg.fit(X_train, y_train)
    print(f"Price prediction R2: {r2_score(y_test, reg.predict(X_test)):.3f}")

    joblib.dump(reg, os.path.join(MODEL_DIR, "price_regressor.pkl"), compress=3)
    joblib.dump({"crop": crop_enc, "region": region_enc},
                os.path.join(MODEL_DIR, "price_prediction_encoders.pkl"))
    print("Saved price prediction model to ml/saved_models/")


if __name__ == "__main__":
    train()
