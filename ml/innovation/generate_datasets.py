"""
Synthetic datasets for the 5 AgriBid AI Innovation Modules.

Same approach as ml/generate_datasets.py: this build environment can't reach
Kaggle, so realistic synthetic data is generated from domain-reasonable rules
instead. Swap in real historical platform data (buyer behavior logs, auction
outcomes, farmer coordinates, buyer logistics data) once available — the
column names below define the contract each training script expects.

Run:
    python ml/innovation/generate_datasets.py
"""
import os
import numpy as np
import pandas as pd

RNG = np.random.default_rng(7)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "datasets")
os.makedirs(DATA_DIR, exist_ok=True)

CROPS = ["Rice", "Wheat", "Maize", "Cotton", "Sugarcane", "Groundnut",
         "Soybean", "Tomato", "Onion", "Chilli", "Turmeric", "Pulses"]


# ---------------------------------------------------------------------------
# MODULE 1: AI Negotiation Assistant
# ---------------------------------------------------------------------------
def generate_negotiation_dataset(n=8000):
    rows = []
    for _ in range(n):
        fair_price = RNG.uniform(1500, 8000)
        asking_ratio = RNG.uniform(0.75, 1.35)
        asking_price = fair_price * asking_ratio

        buyer_flexibility = RNG.uniform(0, 1)       # willingness to pay above fair price
        buyer_history_score = RNG.uniform(0, 1)      # past acceptance rate with this platform
        buyer_order_count = int(RNG.integers(0, 40))
        demand_score = RNG.uniform(0, 100)
        season_match = RNG.integers(0, 2)

        # Acceptance likelihood: higher when asking_ratio is close to/below 1,
        # boosted by buyer flexibility, demand, season match and history.
        accept_logit = (
            -4.5 * (asking_ratio - 1)
            + 2.0 * buyer_flexibility
            + 1.2 * buyer_history_score
            + 0.01 * demand_score
            + 0.4 * season_match
            + RNG.normal(0, 0.6)
        )
        accept_prob = 1 / (1 + np.exp(-accept_logit))
        accepted = int(RNG.random() < accept_prob)

        # "walk-away" ratio: the highest price ratio (vs fair_price) this buyer would accept
        walkaway_ratio = np.clip(
            1.0 + 0.18 * buyer_flexibility + 0.05 * buyer_history_score
            + 0.001 * demand_score + 0.03 * season_match + RNG.normal(0, 0.05),
            0.85, 1.4
        )

        rows.append({
            "fair_price": round(fair_price, 2),
            "asking_price": round(asking_price, 2),
            "asking_ratio": round(asking_ratio, 3),
            "buyer_flexibility": round(buyer_flexibility, 3),
            "buyer_history_score": round(buyer_history_score, 3),
            "buyer_order_count": buyer_order_count,
            "demand_score": round(demand_score, 1),
            "season_match": season_match,
            "accepted": accepted,
            "walkaway_ratio": round(float(walkaway_ratio), 3),
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "negotiation.csv"), index=False)
    print(f"Saved negotiation.csv ({len(df)} rows)")
    return df


# ---------------------------------------------------------------------------
# MODULE 2: AI Auction Success Predictor
# ---------------------------------------------------------------------------
def generate_auction_success_dataset(n=8000):
    rows = []
    quality_map = {"A": 90, "B": 65, "C": 40}
    for _ in range(n):
        fair_price = RNG.uniform(1500, 8000)
        reserve_ratio = RNG.uniform(0.6, 1.3)  # reserve price vs fair market price
        quantity_kg = RNG.uniform(20, 2000)
        quality_grade = RNG.choice(["A", "B", "C"], p=[0.35, 0.4, 0.25])
        quality_score = quality_map[quality_grade]
        demand_score = RNG.uniform(0, 100)
        season_match = RNG.integers(0, 2)
        buyer_activity = RNG.uniform(0, 100)  # how many active buyers browsing right now
        duration_hours = RNG.choice([24, 48, 72, 96])
        has_image = RNG.choice([0, 1], p=[0.25, 0.75])

        success_logit = (
            -3.0 * (reserve_ratio - 0.95)
            + 0.02 * quality_score
            + 0.015 * demand_score
            + 0.015 * buyer_activity
            + 0.5 * season_match
            + 0.4 * has_image
            + 0.002 * duration_hours
            - 0.0008 * quantity_kg
            + RNG.normal(0, 0.5)
        )
        success_prob = 1 / (1 + np.exp(-success_logit))
        success = int(RNG.random() < success_prob)

        rows.append({
            "reserve_ratio": round(reserve_ratio, 3), "quantity_kg": round(quantity_kg, 1),
            "quality_score": quality_score, "demand_score": round(demand_score, 1),
            "season_match": season_match, "buyer_activity": round(buyer_activity, 1),
            "duration_hours": duration_hours, "has_image": has_image,
            "success": success,
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "auction_success.csv"), index=False)
    print(f"Saved auction_success.csv ({len(df)} rows)")
    return df


# ---------------------------------------------------------------------------
# MODULE 3: AI Cooperative Group Formation
# ---------------------------------------------------------------------------
def generate_cooperative_grouping_dataset(n=6000):
    rows = []
    for _ in range(n):
        farmer_count = int(RNG.integers(2, 15))
        total_quantity_kg = farmer_count * RNG.uniform(50, 400)
        quality_avg = RNG.uniform(40, 95)
        demand_score = RNG.uniform(0, 100)
        distance_spread = RNG.uniform(0, 1)  # 0 = same village, 1 = spread across the state

        uplift = (
            2.0 * np.log1p(farmer_count)
            + 0.03 * quality_avg
            + 0.05 * demand_score
            + 0.0015 * total_quantity_kg
            - 6.0 * distance_spread
            + RNG.normal(0, 2.5)
        )
        uplift_pct = float(np.clip(uplift, -5, 45))

        rows.append({
            "farmer_count": farmer_count, "total_quantity_kg": round(total_quantity_kg, 1),
            "quality_avg": round(quality_avg, 1), "demand_score": round(demand_score, 1),
            "distance_spread": round(distance_spread, 3),
            "profit_uplift_pct": round(uplift_pct, 2),
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "cooperative_grouping.csv"), index=False)
    print(f"Saved cooperative_grouping.csv ({len(df)} rows)")
    return df


# ---------------------------------------------------------------------------
# MODULE 4: Carbon-Friendly Buyer Recommendation Engine
# ---------------------------------------------------------------------------
def generate_buyer_recommendation_dataset(n=8000):
    rows = []
    for _ in range(n):
        distance_km = RNG.uniform(2, 800)
        reliability_score = RNG.uniform(30, 100)  # buyer's historical reliability (on-time, honors price)
        emission_factor = RNG.uniform(0.08, 0.35)  # kg CO2 per km per ton transported
        quantity_kg = RNG.uniform(20, 2000)
        price_offer_ratio = RNG.uniform(0.85, 1.2)  # buyer's offer vs fair market price

        tons = quantity_kg / 1000
        carbon_kg = distance_km * emission_factor * tons
        logistics_cost = distance_km * 8 * tons  # ₹8/km/ton, illustrative
        profit = price_offer_ratio * 3500 * tons - logistics_cost  # 3500 illustrative fair ₹/quintal-ish base

        # Historical "farmer satisfaction" with the choice, balancing profit & sustainability
        profit_norm = np.clip(profit / 3000, 0, 2)
        carbon_norm = np.clip(1 - carbon_kg / 250, 0, 1)
        overall_score = np.clip(
            55 * profit_norm / 2 + 30 * carbon_norm + 0.15 * reliability_score + RNG.normal(0, 4),
            0, 100
        )

        rows.append({
            "distance_km": round(distance_km, 1), "reliability_score": round(reliability_score, 1),
            "emission_factor": round(emission_factor, 3), "quantity_kg": round(quantity_kg, 1),
            "price_offer_ratio": round(price_offer_ratio, 3),
            "carbon_kg": round(carbon_kg, 2), "profit": round(profit, 2),
            "overall_score": round(float(overall_score), 1),
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "buyer_recommendation.csv"), index=False)
    print(f"Saved buyer_recommendation.csv ({len(df)} rows)")
    return df


# ---------------------------------------------------------------------------
# MODULE 5: Smart Unsold Produce Rescue Chain
# ---------------------------------------------------------------------------
DESTINATIONS = ["discount_retail", "restaurants", "food_processors", "ngo",
                "animal_feed", "compost", "biofuel"]

# Illustrative per-destination economics: (price_per_kg range, social_impact 0-1, min_shelf_life_hours needed)
DESTINATION_PROFILE = {
    "discount_retail":  ((8, 18), 0.3, 24),
    "restaurants":      ((10, 22), 0.35, 12),
    "food_processors":  ((6, 14), 0.4, 48),
    "ngo":              ((0, 3), 0.95, 6),
    "animal_feed":      ((2, 6), 0.55, 72),
    "compost":          ((0, 2), 0.6, 0),
    "biofuel":          ((1, 4), 0.5, 0),
}


def generate_rescue_chain_dataset(n=9000):
    rows = []
    for _ in range(n):
        destination = RNG.choice(DESTINATIONS)
        (lo, hi), social_impact, min_shelf = DESTINATION_PROFILE[destination]

        quantity_kg = RNG.uniform(10, 500)
        quality_score = RNG.uniform(20, 95)
        shelf_life_hours = RNG.uniform(0, 96)
        distance_km = RNG.uniform(1, 150)
        price_per_kg = RNG.uniform(lo, hi) * (0.5 + quality_score / 190)  # better quality -> better price

        eligible = 1 if shelf_life_hours >= min_shelf else 0
        revenue = price_per_kg * quantity_kg if eligible else price_per_kg * quantity_kg * 0.3
        logistics_cost = distance_km * 2.5
        social_value = social_impact * quantity_kg * 3  # illustrative social-impact weighting

        expected_value = revenue - logistics_cost + social_value + RNG.normal(0, 15)

        rows.append({
            "destination": destination, "quantity_kg": round(quantity_kg, 1),
            "quality_score": round(quality_score, 1), "shelf_life_hours": round(shelf_life_hours, 1),
            "distance_km": round(distance_km, 1), "price_per_kg": round(price_per_kg, 2),
            "eligible": eligible, "social_impact_weight": social_impact,
            "expected_value": round(float(expected_value), 2),
        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "rescue_chain.csv"), index=False)
    print(f"Saved rescue_chain.csv ({len(df)} rows)")
    return df


if __name__ == "__main__":
    generate_negotiation_dataset()
    generate_auction_success_dataset()
    generate_cooperative_grouping_dataset()
    generate_buyer_recommendation_dataset()
    generate_rescue_chain_dataset()
    print("All innovation-module synthetic datasets generated in ml/innovation/datasets/")
