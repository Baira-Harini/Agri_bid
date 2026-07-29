from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from app.extensions import db
from app.models import User, Farmer, Buyer, ReputationScore

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        if user.is_blocked:
            flash("Your account has been blocked by the admin. Contact support.", "danger")
            return render_template("auth/login.html")

        login_user(user)
        flash(f"Welcome back, {user.display_name}!", "success")

        if user.role == "farmer":
            return redirect(url_for("farmer.dashboard"))
        if user.role == "buyer":
            return redirect(url_for("buyer.dashboard"))
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/register/farmer", methods=["GET", "POST"])
def register_farmer():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register_farmer.html")

        user = User(email=email, role="farmer")
        user.set_password(request.form.get("password"))
        db.session.add(user)
        db.session.flush()

        farmer = Farmer(
            user_id=user.id,
            name=request.form.get("name"),
            mobile=request.form.get("mobile"),
            address=request.form.get("address"),
            village=request.form.get("village"),
            state=request.form.get("state"),
            land_area=float(request.form.get("land_area") or 0),
        )
        db.session.add(farmer)
        db.session.flush()

        db.session.add(ReputationScore(farmer_id=farmer.id))
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register_farmer.html")


@auth_bp.route("/register/buyer", methods=["GET", "POST"])
def register_buyer():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register_buyer.html")

        user = User(email=email, role="buyer")
        user.set_password(request.form.get("password"))
        db.session.add(user)
        db.session.flush()

        buyer = Buyer(
            user_id=user.id,
            company_name=request.form.get("company_name"),
            buyer_name=request.form.get("buyer_name"),
            mobile=request.form.get("mobile"),
            location=request.form.get("location"),
            buyer_type=request.form.get("buyer_type", "individual"),
        )
        db.session.add(buyer)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register_buyer.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))
