"""FastAPI application entry point for AI-Powered Campus Commerce Platform."""

from contextlib import asynccontextmanager
import os
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Ensure campus-commerce root is on sys.path so `ml_models` imports cleanly
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.config import settings
from app.database.mongo import client, init_database
from app.services.user_csv_export import sync_users_csv
from app.routes import (
    admin_routes,
    auth_routes,
    exchange_routes,
    notification_routes,
    order_routes,
    product_routes,
    review_routes,
    trust_routes,
)
from ml_models.price_prediction import _ensure_model_loaded


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    sync_users_csv()
    _ensure_model_loaded()
    yield


app = FastAPI(
    title="AI-Powered Campus Commerce API",
    version="2.0.0",
    description="FastAPI + MongoDB + RandomForest Price Prediction + Gmail SMTP Seller Approval",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        settings.FRONTEND_BASE_URL,
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[0-1])\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_routes.router)
app.include_router(product_routes.router)
app.include_router(order_routes.router)
app.include_router(exchange_routes.router)
app.include_router(notification_routes.router)
app.include_router(trust_routes.router)
app.include_router(review_routes.router)
app.include_router(admin_routes.router)


@app.get("/api/health")
def health_check():
    client.admin.command("ping")
    return {"status": "ok", "database": settings.MONGO_DB_NAME}
