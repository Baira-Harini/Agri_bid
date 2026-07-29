# AgriBid AI — Intelligent Crop Selling Ecosystem

A full-stack Flask + MySQL + Bootstrap 5 platform that connects Indian farmers
with buyers through AI-powered crop recommendations, demand/price forecasting,
a smart bidding auction system, a direct marketplace, and more.

> **Beginner-friendly**: this is designed to be cloned and run in VS Code with
> minimal setup. Follow the steps below in order.

---

## 1. What's inside

| Area | Tech |
|---|---|
| Frontend | HTML5, CSS3, Bootstrap 5, vanilla JS |
| Backend | Python 3.10+, Flask, Flask-Login, Flask-WTF (CSRF) |
| Database | MySQL 8 (via SQLAlchemy ORM + PyMySQL driver) |
| AI/ML | scikit-learn (Random Forest), OpenCV (quality grading) |
| Auth | Session-based, password hashing (Werkzeug), role-based access control |

### Feature modules implemented

1. **AI Demand Forecasting** — Random Forest regressor → demand score + High/Medium/Low label
2. **AI Crop Recommendation** — Random Forest classifier → recommended crop + expected profit + demand score, with top-3 alternatives
3. **Market Price Prediction** — Random Forest regressor → predicted price, trend, best selling time
4. **Smart Auction System** — create auctions, place bids, highest bid wins, auto-close on expiry, full bid history
5. **Buyer Discovery Engine** — farmers search buyers by location / type (wholesaler, retailer, exporter, processor)
6. **Collective Selling** — farmers create/join groups to pool produce
7. **Harvest Timing Advisor** — combines the price and demand models into a harvest recommendation
8. **Quality Verification** — OpenCV-based sharpness + color-uniformity analysis → Grade A/B/C
9. **Farmer Reputation System** — trust score, completed orders, badge, average rating
10. **Direct Marketplace** — product listing, cart, demo checkout/orders
11. **Food Waste Rescue** — list surplus produce at a discount, to NGOs, or to processing units
12. **Analytics Dashboards** — separate dashboards for Farmer / Buyer / Admin roles

Plus a full **Admin panel**: manage farmers & buyers (block/unblock), auctions,
crops, transactions, and a reports/analytics page.

### Research-oriented Innovation Modules (new)

Five additional AI modules that go beyond a standard AgriTech marketplace,
each with its own trained model, REST API, dashboard, and explainable-AI
output:

13. **AI Negotiation Assistant** (`/innovation/negotiation`) — given a buyer and
    an asking price, predicts acceptance probability, recommends an optimal
    price and counter-offer, and suggests a negotiation strategy. Buyer
    flexibility/history signals are derived from real bid/order data on the
    platform where available.
14. **AI Auction Success Predictor** (`/innovation/auction-success`) — before
    publishing, scores a draft auction's likely success (0-100%) from reserve
    price, quantity, quality, demand, and listing quality, with concrete
    improvement suggestions.
15. **AI Cooperative Group Formation** (`/innovation/cooperative-groups`) —
    automatically clusters the current farmer with others in the same
    state growing the same crop (from real `farmers`/`crops` data), and
    estimates the % profit uplift from selling collectively.
16. **Carbon-Friendly Buyer Recommendation Engine** (`/innovation/buyer-recommendations`) —
    ranks real registered buyers by a blend of profit, transport distance,
    estimated CO₂, and buyer reliability, with a 0-100 sustainability score.
17. **Smart Unsold Produce Rescue Chain** (`/innovation/rescue-chain`) — for
    unsold produce, scores 7 destination types (discount retail, restaurants,
    food processors, NGOs, animal feed, compost, biofuel) and recommends the
    highest-value + lowest-waste path.

Every module: stores its predictions/explanations in MySQL, exposes a JSON
REST API under `/api/innovation/*`, and explains each prediction using a
**feature-deviation × importance** technique (see
`ml/innovation/predict.py` docstring) — a lightweight, fully-local
explainable-AI approach chosen instead of SHAP to avoid extra native-build
dependencies on Windows.

---

## 2. Prerequisites

- Python 3.10 or newer
- MySQL Server 8.x running locally (or update `config.py` / `.env` to point elsewhere)
- VS Code (recommended) with the Python extension

---

## 3. Setup — step by step

### 3.1 Clone / unzip and open in VS Code

```bash
cd agribid_ai
code .
```

### 3.2 Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3.3 Install dependencies

```bash
pip install -r requirements.txt
```

### 3.4 Configure the database connection

The app is pre-configured to match the spec:
- Database: `agribid_ai`
- User: `root`
- Password: `rohitha@80`
- Host: `localhost`, Port: `3306`

If your MySQL setup differs, copy `.env.example` to `.env` and edit the values:

```bash
cp .env.example .env   # on Windows: copy .env.example .env
```

### 3.5 Create the MySQL database

Open MySQL Workbench / CLI and run:

```sql
CREATE DATABASE IF NOT EXISTS agribid_ai CHARACTER SET utf8mb4;
```

(You do **not** need to run `database/schema.sql` yourself — the next step
creates all tables automatically. `schema.sql` is provided as a reference /
for direct inspection in MySQL Workbench.)

### 3.6 Initialize tables + predefined admin account

```bash
set FLASK_APP=run.py        # Windows (cmd)
$env:FLASK_APP="run.py"     # Windows (PowerShell)
export FLASK_APP=run.py     # macOS / Linux

flask init-db
```

This creates all 17 tables and the predefined admin account:
- Email: `admin@agribid.ai`
- Password: `Admin@123`

### 3.7 (Optional) Load demo sample data

```bash
python seed_sample_data.py
```

Creates 2 demo farmers, 3 demo buyers, sample crops, auctions, a waste-rescue
listing, and a collective group so you have data to explore immediately.
Printed demo logins:
- Farmer: `ramesh.farmer@example.com` / `Farmer@123`
- Buyer: `sunrise.buyer@example.com` / `Buyer@123`

### 3.8 (Re)generate datasets & retrain the ML models (optional)

The trained models already ship inside `ml/saved_models/*.pkl`, so this step
is **optional** — only needed if you want to regenerate the synthetic data or
retrain from scratch:

```bash
python ml/generate_datasets.py
python ml/train_crop_recommendation.py
python ml/train_demand_forecast.py
python ml/train_price_prediction.py
```

The 5 innovation modules have their own datasets/models, generated and trained the same way (also optional — already shipped trained):

```bash
python ml/innovation/generate_datasets.py
python ml/innovation/train_negotiation.py
python ml/innovation/train_auction_success.py
python ml/innovation/train_cooperative_grouping.py
python ml/innovation/train_buyer_recommendation.py
python ml/innovation/train_rescue_chain.py
```

> **About the datasets**: this build environment doesn't have access to
> Kaggle, so `ml/generate_datasets.py` generates realistic **synthetic**
> datasets using agronomic rules of thumb (soil/season/rainfall/temperature
> suitability per crop) instead of the literal Kaggle CSVs mentioned in the
> spec. To use real Kaggle data: download the "Crop Recommendation Dataset"
> and a price/demand dataset from kaggle.com, save them into `ml/datasets/`
> with the same column names used in the generator script, then re-run the
> training scripts above.

### 3.9 Run the app

```bash
python run.py
```

Visit **http://localhost:5000**

---

## 4. Project structure

```
agribid_ai/
├── run.py                     # entry point
├── config.py                  # MySQL + app config (env-overridable)
├── requirements.txt
├── seed_sample_data.py        # optional demo data loader
├── .env.example
├── database/
│   ├── schema.sql              # reference MySQL schema (17 tables)
│   └── sample_data.sql         # reference sample INSERTs
├── ml/
│   ├── generate_datasets.py    # synthetic dataset generator
│   ├── train_crop_recommendation.py
│   ├── train_demand_forecast.py
│   ├── train_price_prediction.py
│   ├── predict.py              # prediction functions used by the Flask app
│   ├── datasets/                # generated CSVs
│   └── saved_models/             # trained .pkl models + encoders (shipped)
└── app/
    ├── __init__.py             # app factory
    ├── extensions.py           # db, login_manager, csrf
    ├── models.py               # SQLAlchemy models (17 tables)
    ├── decorators.py           # @role_required
    ├── routes/
    │   ├── main.py   auth.py   farmer.py   buyer.py
    │   ├── admin.py  auction.py  marketplace.py  api_ml.py
    ├── templates/               # Jinja2 + Bootstrap 5 templates
    └── static/
        ├── css/style.css
        ├── js/main.js
        └── uploads/             # crop/auction images
```

---

## 5. Security notes

- Passwords are hashed with Werkzeug's `generate_password_hash` (never stored in plaintext).
- CSRF protection is enabled globally via Flask-WTF on every POST form.
- Role-based access control (`@role_required`) guards every farmer/buyer/admin route.
- SQL injection is mitigated by using the SQLAlchemy ORM (parameterized queries) everywhere — no raw string-built SQL.
- Sessions use Flask-Login with a signed session cookie and a configurable lifetime.
- Change `SECRET_KEY`, `MYSQL_PASSWORD`, and `ADMIN_PASSWORD` before any real deployment — the shipped values are for local development only.

---

## 6. API documentation (AI prediction endpoints)

All endpoints require an authenticated session (login first) and accept/return JSON.

### `POST /api/ml/crop-recommendation`
```json
{ "soil_type": "Black", "location": "Telangana", "season": "Kharif", "rainfall": 120, "temperature": 28 }
```
→ `{ "crop": "...", "expected_profit": 0, "demand_score": 0, "top3": [...] }`

### `POST /api/ml/demand-forecast`
```json
{ "crop_name": "Rice", "region": "Telangana" }
```
→ `{ "crop": "...", "region": "...", "demand_score": 0, "demand_level": "High|Medium|Low" }`

### `POST /api/ml/price-prediction`
```json
{ "crop_name": "Rice", "region": "Telangana", "historical_price": 3000 }
```
→ `{ "predicted_price": 0, "trend": "Rising|Stable|Falling", "best_selling_time": "..." }`

### `POST /api/ml/harvest-timing`
```json
{ "crop_name": "Rice", "current_price": 3000 }
```
→ `{ "advice": "...", "best_harvest_date": "...", "expected_profit": 0, "price_trend": "...", "demand_level": "..." }`

### Innovation module APIs (`/api/innovation/*`)

`POST /api/innovation/negotiation`
```json
{ "fair_price": 4000, "asking_price": 4300, "buyer_flexibility": 0.6, "buyer_history_score": 0.7, "buyer_order_count": 5, "demand_score": 60, "season_match": 1 }
```
→ `{ "recommended_price": 0, "acceptance_probability": 0, "counter_offer": 0, "strategy": "...", "explanation": [...] }`

`POST /api/innovation/auction-success`
```json
{ "crop_name": "Rice", "quantity_kg": 200, "reserve_price": 3500, "quality_grade": "A", "duration_hours": 48, "fair_price": 3800, "demand_score": 65, "season_match": 1, "buyer_activity": 60, "has_image": 1 }
```
→ `{ "success_score": 0, "recommendations": [...], "explanation": [...] }`

`POST /api/innovation/cooperative-groups`
```json
{ "farmer_count": 5, "total_quantity_kg": 1000, "quality_avg": 75, "demand_score": 60, "distance_spread": 0.3 }
```
→ `{ "profit_uplift_pct": 0, "explanation": [...] }`

`POST /api/innovation/buyer-recommendation`
```json
{ "distance_km": 50, "reliability_score": 80, "buyer_type": "wholesaler", "quantity_kg": 200, "price_offer_ratio": 1.05 }
```
→ `{ "carbon_kg": 0, "profit": 0, "overall_score": 0, "sustainability_score": 0, "explanation": [...] }`

`POST /api/innovation/rescue-chain`
```json
{ "quantity_kg": 100, "quality_score": 70, "shelf_life_hours": 20, "distance_km": 15 }
```
→ `{ "recommended_destination": "...", "recommended_label": "...", "ranked_destinations": [...], "explanation": [...] }`

---

## 7. Known limitations / next steps

- ML models are trained on **synthetic** data (see §3.8) since Kaggle wasn't reachable during this build — swap in real datasets for production-grade accuracy.
- Quality grading (Module 8) uses classic OpenCV heuristics (sharpness + color uniformity), not a trained CNN — a labelled dataset would allow a proper deep-learning classifier.
- Payments are a demo/no-op (`payment_method="demo"`) — integrate a real gateway (Razorpay/Stripe) for production use.
- Auction auto-close runs lazily (checked on each relevant page view) rather than via a background scheduler — for production, add Celery/APScheduler for exact-time closing.

---

Built as a portfolio / hackathon-ready reference implementation. Happy shipping! 🌾
