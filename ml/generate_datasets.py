"""
Synthetic Agricultural Dataset Generator
=========================================

NOTE ON DATA SOURCE:
The spec calls for Kaggle's "Crop Recommendation" and "Agricultural Demand
Forecasting" datasets. This build environment has no internet access to
Kaggle, so this script generates realistic SYNTHETIC datasets with the same
column structure instead, built from agronomic rules of thumb (soil/season/
rainfall/temperature suitability ranges for common Indian crops).

To use real Kaggle data instead:
  1. Download "Crop Recommendation Dataset" and a demand/price dataset from
     kaggle.com onto your machine.
  2. Replace the CSVs in ml/datasets/ with the same column names used below.
  3. Re-run the training scripts (train_crop_recommendation.py etc).

Run this script once before training:
    python ml/generate_datasets.py
"""
import os
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "datasets")
os.makedirs(DATA_DIR, exist_ok=True)

SOIL_TYPES = ["Alluvial", "Black", "Red", "Laterite", "Sandy", "Clay"]
STATES = ["Telangana", "Andhra Pradesh", "Karnataka", "Maharashtra", "Punjab",
          "Uttar Pradesh", "Tamil Nadu", "Madhya Pradesh", "Gujarat", "Bihar"]
SEASONS = ["Kharif", "Rabi", "Zaid"]
CROPS = ["Rice", "Wheat", "Maize", "Cotton", "Sugarcane", "Groundnut",
         "Soybean", "Tomato", "Onion", "Chilli", "Turmeric", "Pulses"]

# Agronomic suitability rules: crop -> (soil types, seasons, rainfall range mm, temp range C)
CROP_RULES = {
    "Rice":       (["Alluvial", "Clay"], ["Kharif"], (150, 300), (22, 35)),
    "Wheat":      (["Alluvial", "Black"], ["Rabi"], (40, 100), (10, 22)),
    "Maize":      (["Red", "Alluvial"], ["Kharif", "Rabi"], (60, 150), (18, 30)),
    "Cotton":     (["Black", "Red"], ["Kharif"], (60, 120), (21, 34)),
    "Sugarcane":  (["Alluvial", "Black"], ["Kharif", "Zaid"], (150, 250), (20, 35)),
    "Groundnut":  (["Sandy", "Red"], ["Kharif", "Zaid"], (50, 120), (22, 32)),
    "Soybean":    (["Black", "Red"], ["Kharif"], (60, 140), (20, 30)),
    "Tomato":     (["Alluvial", "Red", "Laterite"], ["Rabi", "Zaid"], (40, 90), (18, 29)),
    "Onion":      (["Black", "Alluvial"], ["Rabi", "Zaid"], (35, 80), (13, 28)),
    "Chilli":     (["Red", "Black"], ["Kharif", "Rabi"], (50, 100), (20, 32)),
    "Turmeric":   (["Red", "Laterite"], ["Kharif"], (100, 200), (20, 30)),
    "Pulses":     (["Black", "Sandy"], ["Rabi", "Zaid"], (30, 75), (15, 28)),
}


def generate_crop_recommendation_dataset(n=6000):
    rows = []
    crop_names = list(CROP_RULES.keys())
    for _ in range(n):
        crop = RNG.choice(crop_names)
        soils, seasons, rainfall_rng, temp_rng = CROP_RULES[crop]
        soil = RNG.choice(soils) if RNG.random() < 0.85 else RNG.choice(SOIL_TYPES)
        season = RNG.choice(seasons) if RNG.random() < 0.85 else RNG.choice(SEASONS)
        rainfall = round(float(RNG.uniform(*rainfall_rng)), 1)
        temperature = round(float(RNG.uniform(*temp_rng)), 1)
        state = RNG.choice(STATES)

        base_profit = {"Rice": 45000, "Wheat": 38000, "Maize": 32000, "Cotton": 55000,
                        "Sugarcane": 70000, "Groundnut": 42000, "Soybean": 36000,
                        "Tomato": 60000, "Onion": 50000, "Chilli": 65000,
                        "Turmeric": 58000, "Pulses": 34000}[crop]
        expected_profit = round(base_profit * float(RNG.uniform(0.8, 1.25)), 2)
        demand_score = round(float(RNG.uniform(35, 98)), 1)

        rows.append({
            "soil_type": soil, "location": state, "season": season,
            "rainfall": rainfall, "temperature": temperature,
            "crop": crop, "expected_profit": expected_profit, "demand_score": demand_score,
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "crop_recommendation.csv"), index=False)
    print(f"Saved crop_recommendation.csv ({len(df)} rows)")
    return df


def generate_demand_forecast_dataset(n=6000):
    rows = []
    for _ in range(n):
        crop = RNG.choice(CROPS)
        region = RNG.choice(STATES)
        month = int(RNG.integers(1, 13))
        historical_price = round(float(RNG.uniform(1000, 8000)), 2)  # per quintal
        rainfall_index = round(float(RNG.uniform(0, 100)), 1)
        past_demand_index = round(float(RNG.uniform(0, 100)), 1)

        # Demand score influenced by season alignment, past demand, and mild randomness
        seasonal_boost = 15 if month in (6, 7, 8, 9) and crop in ("Rice", "Cotton", "Soybean") else 0
        demand_score = np.clip(
            0.55 * past_demand_index + 0.25 * rainfall_index + seasonal_boost + RNG.normal(0, 8),
            0, 100
        )
        demand_score = round(float(demand_score), 1)
        demand_level = "High" if demand_score >= 70 else ("Medium" if demand_score >= 40 else "Low")

        rows.append({
            "crop": crop, "region": region, "month": month,
            "historical_price": historical_price, "rainfall_index": rainfall_index,
            "past_demand_index": past_demand_index,
            "demand_score": demand_score, "demand_level": demand_level,
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "demand_forecast.csv"), index=False)
    print(f"Saved demand_forecast.csv ({len(df)} rows)")
    return df


def generate_price_prediction_dataset(n=6000):
    rows = []
    for _ in range(n):
        crop = RNG.choice(CROPS)
        region = RNG.choice(STATES)
        historical_price = round(float(RNG.uniform(1000, 8000)), 2)
        demand_score = round(float(RNG.uniform(0, 100)), 1)
        month = int(RNG.integers(1, 13))

        price_multiplier = 1 + (demand_score - 50) / 200 + RNG.normal(0, 0.05)
        predicted_price = round(max(historical_price * price_multiplier, 500), 2)

        rows.append({
            "crop": crop, "region": region, "month": month,
            "historical_price": historical_price, "demand_score": demand_score,
            "predicted_price": predicted_price,
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "price_prediction.csv"), index=False)
    print(f"Saved price_prediction.csv ({len(df)} rows)")
    return df


if __name__ == "__main__":
    generate_crop_recommendation_dataset()
    generate_demand_forecast_dataset()
    generate_price_prediction_dataset()
    print("All synthetic datasets generated in ml/datasets/")
