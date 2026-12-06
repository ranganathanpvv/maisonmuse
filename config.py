
import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Config:

    # ======================================
    # Flask Configuration
    # ======================================

    SECRET_KEY = os.getenv("SECRET_KEY")

    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    # ======================================
    # Turso Database Configuration
    # ======================================

    TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL")

    TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN")

    # ======================================
    # Application Configuration
    # ======================================

    APP_NAME = "Maison Muse"

    CURRENCY = "INR"

    # ======================================
    # Session Configuration
    # ======================================

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"
