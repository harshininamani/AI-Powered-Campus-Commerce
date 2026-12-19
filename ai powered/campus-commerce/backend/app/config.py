"""Application configuration loaded from campus-commerce/.env."""

import os
from dotenv import load_dotenv

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


class Settings:
    PROJECT_ROOT: str = PROJECT_ROOT
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
    MONGO_DB_NAME: str = os.getenv("MONGO_DB_NAME", "campus_commerce_v2")

    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "campus-commerce-dev-jwt-secret")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

    APPROVAL_TOKEN_EXPIRE_HOURS: int = int(os.getenv("APPROVAL_TOKEN_EXPIRE_HOURS", "48"))

    FRONTEND_BASE_URL: str = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
    BACKEND_BASE_URL: str = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

    SMTP_EMAIL: str = os.getenv("SMTP_EMAIL", "").strip()
    SMTP_APP_PASSWORD: str = os.getenv("SMTP_APP_PASSWORD", "").strip()
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))

    TWILIO_ACCOUNT_SID: str = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    TWILIO_AUTH_TOKEN: str = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    TWILIO_FROM_NUMBER: str = os.getenv("TWILIO_FROM_NUMBER", "").strip()
    FAST2SMS_API_KEY: str = os.getenv("FAST2SMS_API_KEY", "").strip()

    EXTERNAL_AI_API_KEY: str = os.getenv("EXTERNAL_AI_API_KEY", "").strip()
    EXTERNAL_AI_API_URL: str = os.getenv("EXTERNAL_AI_API_URL", "").strip()

    UPLOAD_DIR: str = os.path.join(PROJECT_ROOT, "backend", "uploads")


settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
