import os
from urllib.parse import quote_plus
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ---- Flask / Security ----
    SECRET_KEY = os.environ.get("SECRET_KEY", "agribid-ai-dev-secret-change-in-production")
    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(hours=6)

    # ---- MySQL Database ----
    # Update these to match your local MySQL setup if different.
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "rohitha@80")
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = os.environ.get("MYSQL_PORT", "3306")
    MYSQL_DB = os.environ.get("MYSQL_DB", "agribid_ai")

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{quote_plus(MYSQL_USER)}:{quote_plus(MYSQL_PASSWORD)}"
        f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---- Uploads ----
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB

    # ---- ML models ----
    ML_MODELS_DIR = os.path.join(BASE_DIR, "ml", "saved_models")

    # ---- Predefined Admin ----
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@agribid.ai")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@123")
