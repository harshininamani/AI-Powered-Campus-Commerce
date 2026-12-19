"""MongoDB connection, collection handles, indexes, and synthetic demo students + second-hand catalog."""

from datetime import datetime, timezone
import bcrypt
from pymongo import DESCENDING, MongoClient

from app.config import settings
from app.database.catalog_seed import build_secondhand_catalog

client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=4000)
db = client[settings.MONGO_DB_NAME]

# Required collections
students_col = db["students"]
products_col = db["products"]
orders_col = db["orders"]
exchange_requests_col = db["exchange_requests"]
notifications_col = db["notifications"]
email_logs_col = db["email_logs"]
approval_tokens_col = db["approval_tokens"]
reviews_col = db["reviews"]
complaints_col = db["complaints"]
search_history_col = db["search_history"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


def init_database():
    """Create collection indexes and seed synthetic demo students & 44 second-hand listings."""
    students_col.create_index("student_id", unique=True)
    students_col.create_index("email", unique=True)
    students_col.create_index("canonical_email", unique=True, sparse=True)
    products_col.create_index("product_id", unique=True)
    products_col.create_index([("category", 1), ("created_at", DESCENDING)])
    orders_col.create_index("order_id", unique=True)
    exchange_requests_col.create_index("exchange_id", unique=True)
    notifications_col.create_index([("student_id", 1), ("created_at", DESCENDING)])
    email_logs_col.create_index([("sent_at", DESCENDING)])
    approval_tokens_col.create_index("token", unique=True)
    reviews_col.create_index([("product_id", 1), ("created_at", DESCENDING)])
    complaints_col.create_index([("created_at", DESCENDING)])
    search_history_col.create_index([("student_id", 1), ("created_at", DESCENDING)])

    now = utc_now()

    demo_students = [
        {
            "student_id": "KITS101",
            "name": "Rahul Sharma",
            "email": "rahul.kits101@campus.edu",
            "phone": "9876543210",
            "department": "CSE",
            "year": "4th Year",
            "password_hash": hash_password("Rahul@123"),
            "interests": ["Stationery & Study Supplies", "Electronics & Gadgets", "Books & Educational Materials"],
            "created_at": now,
        },
        {
            "student_id": "KITS102",
            "name": "Priya Nair",
            "email": "priya.kits102@campus.edu",
            "phone": "9876501234",
            "department": "CSE",
            "year": "3rd Year",
            "password_hash": hash_password("Priya@123"),
            "interests": ["Books & Educational Materials", "Hostel Essentials", "Bags & Accessories"],
            "created_at": now,
        },
        {
            "student_id": "KITS103",
            "name": "Karthik Reddy",
            "email": "karthik.kits103@campus.edu",
            "phone": "9845011223",
            "department": "ECE",
            "year": "2nd Year",
            "password_hash": hash_password("Karthik@123"),
            "interests": ["Electronics & Gadgets", "Sports & Fitness", "Clothing & Fashion"],
            "created_at": now,
        },
        {
            "student_id": "KITS104",
            "name": "Ananya Verma",
            "email": "ananya.kits104@campus.edu",
            "phone": "9811223344",
            "department": "IT",
            "year": "3rd Year",
            "password_hash": hash_password("Ananya@123"),
            "role": "student",
            "is_verified": True,
            "is_active": True,
            "interests": ["Clothing & Fashion", "Hostel Essentials", "Bags & Accessories"],
            "created_at": now,
        },
        {
            "student_id": "ADMIN001",
            "name": "Campus Admin",
            "email": "admin@campus.edu",
            "phone": "9000000001",
            "department": "Administration",
            "year": "Admin",
            "password_hash": hash_password("Admin@123"),
            "role": "admin",
            "is_verified": True,
            "is_active": True,
            "interests": [],
            "created_at": now,
        },
    ]

    # 4 Real Team Product-Owner Accounts connected to all seeded marketplace items
    team_owners = [
        {
            "student_id": "KITSE7",
            "name": "Harshini",
            "email": "harshininamani06@gmail.com",
            "canonical_email": "harshininamani06@gmail.com",
            "phone": "7661945180",
            "department": "CSE",
            "year": "4th Year",
            "default_password": "harshini123",
            "role": "student",
        },
        {
            "student_id": "KITS5F6",
            "name": "Shravya",
            "email": "shravyagotte31@gmail.com",
            "canonical_email": "shravyagotte31@gmail.com",
            "phone": "9346470685",
            "department": "CSE",
            "year": "4th Year",
            "default_password": "shravya123",
            "role": "student",
        },
        {
            "student_id": "KITS19",
            "name": "Vamshi",
            "email": "vamshikanakanala6@gmail.com",
            "canonical_email": "vamshikanakanala6@gmail.com",
            "phone": "7093515607",
            "department": "CSE",
            "year": "4th Year",
            "default_password": "vamshi123",
            "role": "student",
        },
        {
            "student_id": "KITS20",
            "name": "Anjali",
            "email": "anjali.kaniganti04@gmail.com",
            "canonical_email": "anjalikaniganti04@gmail.com",
            "phone": "9398906518",
            "department": "CSE",
            "year": "4th Year",
            "default_password": "anjali123",
            "role": "student",
        },
    ]

    for stu in demo_students:
        stu.setdefault("role", "student")
        stu.setdefault("is_verified", True)
        stu.setdefault("is_active", True)
        if not students_col.find_one({"student_id": stu["student_id"]}):
            students_col.insert_one(stu)

    for owner in team_owners:
        existing = students_col.find_one(
            {"$or": [{"student_id": owner["student_id"]}, {"canonical_email": owner["canonical_email"]}, {"email": owner["email"]}]}
        )
        if existing:
            students_col.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "name": owner["name"],
                        "email": owner["email"],
                        "canonical_email": owner["canonical_email"],
                        "phone": owner["phone"],
                        "is_verified": True,
                        "is_active": True,
                    }
                },
            )
        else:
            students_col.insert_one(
                {
                    "student_id": owner["student_id"],
                    "name": owner["name"],
                    "email": owner["email"],
                    "canonical_email": owner["canonical_email"],
                    "phone": owner["phone"],
                    "department": owner["department"],
                    "year": owner["year"],
                    "password_hash": hash_password(owner["default_password"]),
                    "role": owner["role"],
                    "is_verified": True,
                    "is_active": True,
                    "interests": ["Clothing & Fashion", "Stationery & Study Supplies", "Electronics & Gadgets", "Books & Educational Materials"],
                    "created_at": now,
                }
            )

    students_col.update_many({"role": {"$exists": False}}, {"$set": {"role": "student"}})
    students_col.update_many({"is_verified": {"$exists": False}}, {"$set": {"is_verified": True}})
    students_col.update_many({"is_active": {"$exists": False}}, {"$set": {"is_active": True}})

    old_demo_ids = {"KITS101", "KITS102", "KITS103", "KITS104", "KITSE7", "KITS5F6", "KITS19", "KITS20"}
    first_item = products_col.find_one({"product_id": "PRD-1001"})
    last_item = products_col.find_one({"product_id": "PRD-1044"})
    needs_seed = (
        not first_item
        or first_item.get("seller_student_id") != "KITSE7"
        or not last_item
        or last_item.get("seller_student_id") != "KITS20"
    )
    if needs_seed:
        products_col.delete_many({"product_id": {"$regex": r"^PRD-10"}})
        products_col.delete_many({"seller_student_id": {"$in": list(old_demo_ids)}, "product_id": {"$regex": r"^PRD-10"}})
        products_col.insert_many(build_secondhand_catalog(now))
