"""Exports registered user profiles, bcrypt password hashes, and login timestamps to CSV safely."""

import csv
import os

from app.config import settings
from app.database.mongo import students_col

USER_CSV_PATH = os.path.join(settings.PROJECT_ROOT, "dataset", "registered_users.csv")

CSV_FIELDS = [
    "student_id",
    "name",
    "email",
    "phone",
    "department",
    "year",
    "role",
    "is_verified",
    "is_active",
    "created_at",
    "last_login_at",
    "login_count",
    "password_hash",
]


def _iso(dt) -> str:
    if dt is None:
        return ""
    return dt.isoformat() if hasattr(dt, "isoformat") else str(dt)


def sync_users_csv(target_path: str | None = None) -> str | None:
    """Write all registered accounts and login metadata (bcrypt-hashed, never plaintext) to CSV."""
    if os.environ.get("PYTEST_CURRENT_TEST") and target_path is None:
        return None

    out_path = target_path or USER_CSV_PATH
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    users = list(students_col.find({}, {"_id": 0}).sort("created_at", 1))

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for u in users:
            writer.writerow(
                {
                    "student_id": u.get("student_id", ""),
                    "name": u.get("name", ""),
                    "email": u.get("email", ""),
                    "phone": u.get("phone", ""),
                    "department": u.get("department", ""),
                    "year": u.get("year", ""),
                    "role": u.get("role", "student"),
                    "is_verified": bool(u.get("is_verified", False)),
                    "is_active": bool(u.get("is_active", True)),
                    "created_at": _iso(u.get("created_at")),
                    "last_login_at": _iso(u.get("last_login_at")),
                    "login_count": int(u.get("login_count") or 0),
                    "password_hash": u.get("password_hash", ""),
                }
            )
    return out_path
