from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("farmer", "buyer", "admin", name="user_role"), nullable=False)
    is_blocked = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    farmer_profile = db.relationship("Farmer", backref="user", uselist=False, cascade="all, delete-orphan")
    buyer_profile = db.relationship("Buyer", backref="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    @property
    def display_name(self):
        if self.role == "farmer" and self.farmer_profile:
            return self.farmer_profile.name
        if self.role == "buyer" and self.buyer_profile:
            return self.buyer_profile.buyer_name
        return self.email


class Farmer(db.Model):
    __tablename__ = "farmers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    mobile = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(255))
    village = db.Column(db.String(120))
    state = db.Column(db.String(120))
    land_area = db.Column(db.Float, default=0)

    crops = db.relationship("Crop", backref="farmer", lazy="dynamic")
    auctions = db.relationship("Auction", backref="farmer", lazy="dynamic")


class Buyer(db.Model):
    __tablename__ = "buyers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    company_name = db.Column(db.String(150))
    buyer_name = db.Column(db.String(120), nullable=False)
    mobile = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(150))
    buyer_type = db.Column(db.Enum("wholesaler", "retailer", "exporter", "processor", "individual",
                                    name="buyer_type"), default="individual")

    bids = db.relationship("Bid", backref="buyer", lazy="dynamic")


class Crop(db.Model):
    __tablename__ = "crops"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    variety = db.Column(db.String(120))
    quantity_kg = db.Column(db.Float, default=0)
    image_path = db.Column(db.String(255))
    grade = db.Column(db.String(5))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class CropRecommendation(db.Model):
    __tablename__ = "crop_recommendations"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"))
    soil_type = db.Column(db.String(60))
    location = db.Column(db.String(120))
    season = db.Column(db.String(30))
    rainfall = db.Column(db.Float)
    temperature = db.Column(db.Float)
    recommended_crop = db.Column(db.String(120))
    expected_profit = db.Column(db.Float)
    demand_score = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class DemandForecast(db.Model):
    __tablename__ = "demand_forecasts"

    id = db.Column(db.Integer, primary_key=True)
    crop_name = db.Column(db.String(120))
    region = db.Column(db.String(120))
    demand_score = db.Column(db.Float)
    demand_level = db.Column(db.String(20))  # High / Medium / Low
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Auction(db.Model):
    __tablename__ = "auctions"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey("crops.id"))
    crop_name = db.Column(db.String(120), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    minimum_price = db.Column(db.Float, nullable=False)
    image_path = db.Column(db.String(255))
    status = db.Column(db.Enum("open", "closed", name="auction_status"), default="open")
    winning_bid_id = db.Column(db.Integer, db.ForeignKey("bids.id", use_alter=True, name="fk_winning_bid"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    closes_at = db.Column(db.DateTime)

    bids = db.relationship("Bid", backref="auction", lazy="dynamic", foreign_keys="Bid.auction_id")

    @property
    def highest_bid(self):
        return self.bids.order_by(Bid.amount.desc()).first()


class Bid(db.Model):
    __tablename__ = "bids"

    id = db.Column(db.Integer, primary_key=True)
    auction_id = db.Column(db.Integer, db.ForeignKey("auctions.id"), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("buyers.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("buyers.id"), nullable=False)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey("crops.id"))
    source = db.Column(db.Enum("auction", "marketplace", "waste_rescue", name="order_source"), default="marketplace")
    quantity_kg = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.Enum("pending", "confirmed", "delivered", "cancelled", name="order_status"),
                        default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    crop = db.relationship("Crop")
    buyer = db.relationship("Buyer", backref="orders")
    farmer = db.relationship("Farmer", backref="orders")


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default="demo")
    status = db.Column(db.Enum("success", "pending", "failed", name="txn_status"), default="success")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Rating(db.Model):
    __tablename__ = "ratings"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("buyers.id"), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"))
    stars = db.Column(db.Integer, nullable=False)  # 1-5
    comment = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ReputationScore(db.Model):
    __tablename__ = "reputation_scores"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False, unique=True)
    completed_orders = db.Column(db.Integer, default=0)
    average_rating = db.Column(db.Float, default=0)
    quality_consistency = db.Column(db.Float, default=0)  # 0-100
    trust_score = db.Column(db.Float, default=0)  # 0-100
    badge = db.Column(db.String(30), default="New Seller")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class QualityReport(db.Model):
    __tablename__ = "quality_reports"

    id = db.Column(db.Integer, primary_key=True)
    crop_id = db.Column(db.Integer, db.ForeignKey("crops.id"), nullable=True)
    image_path = db.Column(db.String(255))
    sharpness_score = db.Column(db.Float)
    color_uniformity = db.Column(db.Float)
    defect_score = db.Column(db.Float)
    grade = db.Column(db.String(5))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class CollectiveGroup(db.Model):
    __tablename__ = "collective_groups"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    crop_focus = db.Column(db.String(120))
    created_by = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    total_quantity_kg = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    members = db.relationship("GroupMember", backref="group", lazy="dynamic")


class GroupMember(db.Model):
    __tablename__ = "group_members"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("collective_groups.id"), nullable=False)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    contributed_kg = db.Column(db.Float, default=0)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)


class WasteRescue(db.Model):
    __tablename__ = "waste_rescue"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    crop_name = db.Column(db.String(120), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    discount_price = db.Column(db.Float, nullable=False)
    destination = db.Column(db.Enum("discount_sale", "ngo", "processing_unit", name="waste_destination"),
                             default="discount_sale")
    status = db.Column(db.Enum("available", "claimed", name="waste_status"), default="available")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# INNOVATION MODULE 1: AI Negotiation Assistant
# ---------------------------------------------------------------------------
class NegotiationRecommendation(db.Model):
    __tablename__ = "negotiation_recommendations"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("buyers.id"), nullable=False)
    crop_name = db.Column(db.String(120), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    farmer_asking_price = db.Column(db.Float, nullable=False)
    recommended_price = db.Column(db.Float, nullable=False)
    acceptance_probability = db.Column(db.Float, nullable=False)  # 0-100
    strategy = db.Column(db.Text)
    counter_offer = db.Column(db.Float)
    explanation_json = db.Column(db.Text)  # JSON list of {factor, impact, detail}
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    farmer = db.relationship("Farmer")
    buyer = db.relationship("Buyer")


# ---------------------------------------------------------------------------
# INNOVATION MODULE 2: AI Auction Success Predictor
# ---------------------------------------------------------------------------
class AuctionSuccessPrediction(db.Model):
    __tablename__ = "auction_success_predictions"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    auction_id = db.Column(db.Integer, db.ForeignKey("auctions.id"), nullable=True)
    crop_name = db.Column(db.String(120), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    reserve_price = db.Column(db.Float, nullable=False)
    quality_grade = db.Column(db.String(5))
    duration_hours = db.Column(db.Integer)
    success_score = db.Column(db.Float, nullable=False)  # 0-100
    recommendations_json = db.Column(db.Text)  # JSON list of improvement tips
    explanation_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    farmer = db.relationship("Farmer")


# ---------------------------------------------------------------------------
# INNOVATION MODULE 3: AI Cooperative Group Formation
# ---------------------------------------------------------------------------
class CooperativeGroupSuggestion(db.Model):
    __tablename__ = "cooperative_group_suggestions"

    id = db.Column(db.Integer, primary_key=True)
    crop_name = db.Column(db.String(120), nullable=False)
    region = db.Column(db.String(120), nullable=False)
    farmer_ids_csv = db.Column(db.String(500), nullable=False)  # comma-separated Farmer IDs
    farmer_count = db.Column(db.Integer, nullable=False)
    total_quantity_kg = db.Column(db.Float, nullable=False)
    estimated_profit_uplift_pct = db.Column(db.Float, nullable=False)
    reasoning = db.Column(db.Text)
    explanation_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# INNOVATION MODULE 4: Carbon-Friendly Buyer Recommendation Engine
# ---------------------------------------------------------------------------
class BuyerRecommendation(db.Model):
    __tablename__ = "buyer_recommendations"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("buyers.id"), nullable=False)
    crop_name = db.Column(db.String(120), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    distance_km = db.Column(db.Float, nullable=False)
    estimated_carbon_kg = db.Column(db.Float, nullable=False)
    estimated_profit = db.Column(db.Float, nullable=False)
    sustainability_score = db.Column(db.Float, nullable=False)  # 0-100
    overall_score = db.Column(db.Float, nullable=False)  # 0-100
    explanation_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    farmer = db.relationship("Farmer")
    buyer = db.relationship("Buyer")


# ---------------------------------------------------------------------------
# INNOVATION MODULE 5: Smart Unsold Produce Rescue Chain
# ---------------------------------------------------------------------------
class RescueChainRecommendation(db.Model):
    __tablename__ = "rescue_chain_recommendations"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    waste_rescue_id = db.Column(db.Integer, db.ForeignKey("waste_rescue.id"), nullable=True)
    crop_name = db.Column(db.String(120), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    quality_grade = db.Column(db.String(5))
    recommended_destination = db.Column(db.String(30), nullable=False)
    destination_scores_json = db.Column(db.Text)  # JSON: {destination: {expected_value, revenue, social_impact}}
    explanation_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    farmer = db.relationship("Farmer")
