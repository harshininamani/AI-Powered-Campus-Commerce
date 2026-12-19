from datetime import datetime, timezone
from pymongo import MongoClient, DESCENDING
from pymongo.errors import PyMongoError
from werkzeug.security import generate_password_hash
from config import Config

mongo_client = MongoClient(
    Config.MONGO_URI,
    serverSelectionTimeoutMS=3000,
)
db = mongo_client[Config.MONGO_DB_NAME]

# 7 core MongoDB collections required by the architecture
users_col = db["users"]
products_col = db["products"]
transactions_col = db["transactions"]
reviews_col = db["reviews"]
complaints_col = db["complaints"]
notifications_col = db["notifications"]
search_history_col = db["search_history"]


def utc_now():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


def check_db_connection():
    """Return (is_connected: bool, message: str)."""
    try:
        mongo_client.admin.command("ping")
        return True, f"Connected to MongoDB ({Config.MONGO_DB_NAME})"
    except PyMongoError as exc:
        return False, f"MongoDB unavailable: {exc}"


def ensure_indexes_and_admin():
    """Create useful indexes and guarantee default admin account exists."""
    users_col.create_index("email", unique=True)
    products_col.create_index([("category", 1), ("created_at", DESCENDING)])
    transactions_col.create_index("order_code", unique=True)
    reviews_col.create_index([("created_at", DESCENDING)])
    complaints_col.create_index([("created_at", DESCENDING)])
    notifications_col.create_index([("user_id", 1), ("created_at", DESCENDING)])
    search_history_col.create_index([("user_id", 1), ("created_at", DESCENDING)])

    admin_email = Config.ADMIN_EMAIL.strip().lower()
    if not users_col.find_one({"email": admin_email}):
        users_col.insert_one(
            {
                "full_name": "Campus Admin",
                "email": admin_email,
                "college_id": "ADMIN-001",
                "password_hash": generate_password_hash(Config.ADMIN_PASSWORD),
                "role": "admin",
                "is_verified": True,
                "verification_code": "VERIFIED",
                "is_active": True,
                "interests": [],
                "created_at": utc_now(),
            }
        )


def create_notification(user_id, title, message, link="/"):
    """Insert an in-app notification for a user."""
    if not user_id:
        return
    notifications_col.insert_one(
        {
            "user_id": str(user_id),
            "title": title,
            "message": message,
            "link": link,
            "is_read": False,
            "created_at": utc_now(),
        }
    )
