import os
from flask import Flask, render_template
from config import Config
from app.extensions import db, login_manager, csrf


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["ML_MODELS_DIR"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"
    csrf.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.farmer import farmer_bp
    from app.routes.buyer import buyer_bp
    from app.routes.admin import admin_bp
    from app.routes.auction import auction_bp
    from app.routes.marketplace import marketplace_bp
    from app.routes.api_ml import api_ml_bp
    from app.routes.main import main_bp
    from app.routes.innovation import innovation_bp
    from app.routes.api_innovation import api_innovation_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(farmer_bp, url_prefix="/farmer")
    app.register_blueprint(buyer_bp, url_prefix="/buyer")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(auction_bp, url_prefix="/auction")
    app.register_blueprint(marketplace_bp, url_prefix="/marketplace")
    app.register_blueprint(api_ml_bp, url_prefix="/api/ml")
    csrf.exempt(api_ml_bp)
    app.register_blueprint(innovation_bp, url_prefix="/innovation")
    app.register_blueprint(api_innovation_bp, url_prefix="/api/innovation")
    csrf.exempt(api_innovation_bp)

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.cli.command("init-db")
    def init_db():
        """Create all tables and seed the predefined admin account."""
        from app.models import User
        db.create_all()
        admin_email = app.config["ADMIN_EMAIL"]
        if not User.query.filter_by(email=admin_email).first():
            admin = User(email=admin_email, role="admin")
            admin.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin)
            db.session.commit()
            print(f"Created admin account: {admin_email}")
        print("Database initialized.")

    return app
