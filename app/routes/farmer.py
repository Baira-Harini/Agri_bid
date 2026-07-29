import os
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user

from app.extensions import db
from app.decorators import role_required
from app.models import (
    Farmer, Crop, Auction, Order, ReputationScore, CropRecommendation,
    CollectiveGroup, GroupMember, WasteRescue, QualityReport, Buyer
)
from ml.predict import (
    predict_crop_recommendation, predict_demand_forecast,
    predict_price, predict_harvest_timing, grade_crop_image
)

farmer_bp = Blueprint("farmer", __name__)


def _farmer():
    return Farmer.query.filter_by(user_id=current_user.id).first_or_404()


@farmer_bp.route("/dashboard")
@login_required
@role_required("farmer")
def dashboard():
    farmer = _farmer()
    reputation = ReputationScore.query.filter_by(farmer_id=farmer.id).first()
    auctions = Auction.query.filter_by(farmer_id=farmer.id).order_by(Auction.created_at.desc()).limit(5).all()
    orders = Order.query.filter_by(farmer_id=farmer.id).all()
    revenue = sum(o.total_amount for o in orders if o.status in ("confirmed", "delivered"))

    return render_template(
        "farmer/dashboard.html",
        farmer=farmer,
        reputation=reputation,
        auctions=auctions,
        orders=orders,
        revenue=revenue,
    )


@farmer_bp.route("/crop-recommendation", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def crop_recommendation():
    result = None
    if request.method == "POST":
        soil_type = request.form.get("soil_type")
        location = request.form.get("location")
        season = request.form.get("season")
        rainfall = float(request.form.get("rainfall") or 0)
        temperature = float(request.form.get("temperature") or 0)

        result = predict_crop_recommendation(soil_type, location, season, rainfall, temperature)

        rec = CropRecommendation(
            farmer_id=_farmer().id,
            soil_type=soil_type, location=location, season=season,
            rainfall=rainfall, temperature=temperature,
            recommended_crop=result["crop"],
            expected_profit=result["expected_profit"],
            demand_score=result["demand_score"],
        )
        db.session.add(rec)
        db.session.commit()

    return render_template("farmer/crop_recommendation.html", result=result)


@farmer_bp.route("/demand-forecast")
@login_required
@role_required("farmer")
def demand_forecast():
    crop_name = request.args.get("crop", "Tomato")
    region = request.args.get("region", "Telangana")
    forecast = predict_demand_forecast(crop_name, region)
    return render_template("farmer/demand_forecast.html", forecast=forecast, crop_name=crop_name, region=region)


@farmer_bp.route("/harvest-advisor", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def harvest_advisor():
    result = None
    if request.method == "POST":
        crop_name = request.form.get("crop_name")
        current_price = float(request.form.get("current_price") or 0)
        result = predict_harvest_timing(crop_name, current_price)
    return render_template("farmer/harvest_advisor.html", result=result)


@farmer_bp.route("/quality-check", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def quality_check():
    result = None
    if request.method == "POST":
        file = request.files.get("crop_image")
        crop_id = request.form.get("crop_id")
        if file and file.filename:
            filename = secure_filename(file.filename)
            save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            file.save(save_path)

            result = grade_crop_image(save_path)

            report = QualityReport(
                crop_id=crop_id or None,
                image_path=f"uploads/{filename}",
                sharpness_score=result["sharpness_score"],
                color_uniformity=result["color_uniformity"],
                defect_score=result["defect_score"],
                grade=result["grade"],
            )
            db.session.add(report)
            db.session.commit()
        else:
            flash("Please upload a crop image.", "warning")

    crops = Crop.query.filter_by(farmer_id=_farmer().id).all()
    return render_template("farmer/quality_check.html", result=result, crops=crops)


@farmer_bp.route("/crops/new", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def add_crop():
    if request.method == "POST":
        image_path = None
        file = request.files.get("image")
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
            image_path = f"uploads/{filename}"

        crop = Crop(
            farmer_id=_farmer().id,
            name=request.form.get("name"),
            variety=request.form.get("variety"),
            quantity_kg=float(request.form.get("quantity_kg") or 0),
            image_path=image_path,
        )
        db.session.add(crop)
        db.session.commit()
        flash("Crop added successfully.", "success")
        return redirect(url_for("farmer.dashboard"))

    return render_template("farmer/add_crop.html")


@farmer_bp.route("/groups")
@login_required
@role_required("farmer")
def groups():
    all_groups = CollectiveGroup.query.order_by(CollectiveGroup.created_at.desc()).all()
    my_group_ids = {gm.group_id for gm in GroupMember.query.filter_by(farmer_id=_farmer().id)}
    return render_template("farmer/groups.html", groups=all_groups, my_group_ids=my_group_ids)


@farmer_bp.route("/groups/new", methods=["POST"])
@login_required
@role_required("farmer")
def create_group():
    group = CollectiveGroup(
        name=request.form.get("name"),
        crop_focus=request.form.get("crop_focus"),
        created_by=_farmer().id,
    )
    db.session.add(group)
    db.session.flush()
    db.session.add(GroupMember(group_id=group.id, farmer_id=_farmer().id,
                                contributed_kg=float(request.form.get("contributed_kg") or 0)))
    db.session.commit()
    flash("Collective group created.", "success")
    return redirect(url_for("farmer.groups"))


@farmer_bp.route("/groups/<int:group_id>/join", methods=["POST"])
@login_required
@role_required("farmer")
def join_group(group_id):
    farmer = _farmer()
    existing = GroupMember.query.filter_by(group_id=group_id, farmer_id=farmer.id).first()
    if not existing:
        gm = GroupMember(group_id=group_id, farmer_id=farmer.id,
                          contributed_kg=float(request.form.get("contributed_kg") or 0))
        db.session.add(gm)
        group = CollectiveGroup.query.get(group_id)
        group.total_quantity_kg = (group.total_quantity_kg or 0) + gm.contributed_kg
        db.session.commit()
        flash("Joined group successfully.", "success")
    return redirect(url_for("farmer.groups"))


@farmer_bp.route("/waste-rescue", methods=["GET", "POST"])
@login_required
@role_required("farmer")
def waste_rescue():
    if request.method == "POST":
        item = WasteRescue(
            farmer_id=_farmer().id,
            crop_name=request.form.get("crop_name"),
            quantity_kg=float(request.form.get("quantity_kg") or 0),
            discount_price=float(request.form.get("discount_price") or 0),
            destination=request.form.get("destination", "discount_sale"),
        )
        db.session.add(item)
        db.session.commit()
        flash("Listed in Food Waste Rescue marketplace.", "success")
        return redirect(url_for("farmer.waste_rescue"))

    my_items = WasteRescue.query.filter_by(farmer_id=_farmer().id).order_by(WasteRescue.created_at.desc()).all()
    return render_template("farmer/waste_rescue.html", items=my_items)


@farmer_bp.route("/buyer-discovery")
@login_required
@role_required("farmer")
def buyer_discovery():
    query = Buyer.query
    location = request.args.get("location", "").strip()
    buyer_type = request.args.get("buyer_type", "").strip()

    if location:
        query = query.filter(Buyer.location.ilike(f"%{location}%"))
    if buyer_type:
        query = query.filter_by(buyer_type=buyer_type)

    buyers = query.order_by(Buyer.company_name).all()
    return render_template("farmer/buyer_discovery.html", buyers=buyers, location=location, buyer_type=buyer_type)
