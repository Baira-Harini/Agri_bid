"""
Sample data seeder for AgriBid AI.

Run AFTER `flask init-db` (which creates tables + the admin account):

    python seed_sample_data.py

This creates a handful of demo farmers, buyers, crops, auctions, and a
waste-rescue listing so you have something to click around immediately
after setup. Safe to re-run — it skips records that already exist.
"""
from app import create_app
from app.extensions import db
from app.models import (
    User, Farmer, Buyer, Crop, Auction, WasteRescue, ReputationScore, CollectiveGroup
)

app = create_app()

SAMPLE_FARMERS = [
    dict(email="ramesh.farmer@example.com", password="Farmer@123", name="Ramesh Reddy",
         mobile="9876500001", address="Village Road", village="Mahbubnagar", state="Telangana", land_area=5.5),
    dict(email="lakshmi.farmer@example.com", password="Farmer@123", name="Lakshmi Devi",
         mobile="9876500002", address="Main Street", village="Guntur", state="Andhra Pradesh", land_area=3.0),
]

SAMPLE_BUYERS = [
    dict(email="sunrise.buyer@example.com", password="Buyer@123", company_name="Sunrise Wholesale Traders",
         buyer_name="Arjun Mehta", mobile="9876511001", location="Hyderabad", buyer_type="wholesaler"),
    dict(email="freshmart.buyer@example.com", password="Buyer@123", company_name="FreshMart Retail",
         buyer_name="Priya Nair", mobile="9876511002", location="Bengaluru", buyer_type="retailer"),
    dict(email="globalexports.buyer@example.com", password="Buyer@123", company_name="Global Agro Exports",
         buyer_name="Vikram Singh", mobile="9876511003", location="Mumbai", buyer_type="exporter"),
]


def get_or_create_user(email, password, role):
    user = User.query.filter_by(email=email).first()
    if user:
        return user
    user = User(email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    return user


def seed():
    with app.app_context():
        farmers = []
        for f in SAMPLE_FARMERS:
            user = get_or_create_user(f["email"], f["password"], "farmer")
            farmer = Farmer.query.filter_by(user_id=user.id).first()
            if not farmer:
                farmer = Farmer(user_id=user.id, name=f["name"], mobile=f["mobile"], address=f["address"],
                                 village=f["village"], state=f["state"], land_area=f["land_area"])
                db.session.add(farmer)
                db.session.flush()
                db.session.add(ReputationScore(farmer_id=farmer.id, completed_orders=0,
                                                average_rating=0, trust_score=50, badge="New Seller"))
            farmers.append(farmer)

        buyers = []
        for b in SAMPLE_BUYERS:
            user = get_or_create_user(b["email"], b["password"], "buyer")
            buyer = Buyer.query.filter_by(user_id=user.id).first()
            if not buyer:
                buyer = Buyer(user_id=user.id, company_name=b["company_name"], buyer_name=b["buyer_name"],
                               mobile=b["mobile"], location=b["location"], buyer_type=b["buyer_type"])
                db.session.add(buyer)
            buyers.append(buyer)

        db.session.commit()

        if Crop.query.count() == 0:
            crop1 = Crop(farmer_id=farmers[0].id, name="Tomato", variety="Hybrid Roma", quantity_kg=500, grade="A")
            crop2 = Crop(farmer_id=farmers[1].id, name="Cotton", variety="Bt Cotton", quantity_kg=1200, grade="B")
            db.session.add_all([crop1, crop2])
            db.session.commit()

            db.session.add(Auction(
                farmer_id=farmers[0].id, crop_id=crop1.id, crop_name="Tomato",
                quantity_kg=500, minimum_price=15000,
            ))
            db.session.add(Auction(
                farmer_id=farmers[1].id, crop_id=crop2.id, crop_name="Cotton",
                quantity_kg=1200, minimum_price=60000,
            ))
            db.session.commit()

        if WasteRescue.query.count() == 0:
            db.session.add(WasteRescue(
                farmer_id=farmers[0].id, crop_name="Tomato (surplus)",
                quantity_kg=80, discount_price=8, destination="discount_sale",
            ))
            db.session.commit()

        if CollectiveGroup.query.count() == 0:
            db.session.add(CollectiveGroup(
                name="Mahbubnagar Cotton Growers", crop_focus="Cotton",
                created_by=farmers[1].id, total_quantity_kg=1200,
            ))
            db.session.commit()

        print("Sample data seeded successfully.")
        print("Demo logins:")
        for f in SAMPLE_FARMERS:
            print(f"  Farmer -> {f['email']} / {f['password']}")
        for b in SAMPLE_BUYERS:
            print(f"  Buyer  -> {b['email']} / {b['password']}")


if __name__ == "__main__":
    seed()
