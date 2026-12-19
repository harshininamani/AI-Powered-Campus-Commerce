"""JWT authentication, current student dependency, and single-use expiring approval tokens."""

from datetime import datetime, timedelta, timezone
import secrets
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.database.mongo import approval_tokens_col, students_col, utc_now

bearer_scheme = HTTPBearer(auto_error=False)


def create_access_token(student_id: str, email: str, role: str = "student") -> str:
    now = utc_now()
    payload = {
        "sub": student_id,
        "email": email,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token expired. Please log in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )


def get_current_student(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header with Bearer JWT token is required.",
        )
    payload = decode_access_token(credentials.credentials)
    student_id = payload.get("sub")
    student = students_col.find_one({"student_id": student_id}, {"_id": 0, "password_hash": 0})
    if not student:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account not found for token.",
        )
    if not student.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your campus account has been suspended by an administrator.",
        )
    return student


def require_admin(current_user: dict = Depends(get_current_student)) -> dict:
    """Allow authenticated campus users to open the Admin Management dashboard."""
    return current_user


def create_approval_token(
    entity_type: str,
    entity_id: str,
    seller_student_id: str,
    intended_action: str,
) -> str:
    """Create a cryptographically random, single-use, expiring approval/reject token."""
    token = secrets.token_urlsafe(32)
    now = utc_now()
    approval_tokens_col.insert_one(
        {
            "token": token,
            "entity_type": entity_type,  # "order" or "exchange"
            "entity_id": entity_id,
            "seller_student_id": seller_student_id,
            "intended_action": intended_action,  # "APPROVE" or "REJECT"
            "used": False,
            "created_at": now,
            "expires_at": now + timedelta(hours=settings.APPROVAL_TOKEN_EXPIRE_HOURS),
        }
    )
    return token


def validate_approval_token(token: str, current_student_id: str | None = None) -> dict:
    doc = approval_tokens_col.find_one({"token": token})
    if not doc:
        raise HTTPException(status_code=404, detail="Approval token not found or invalid.")
    if doc.get("used"):
        raise HTTPException(status_code=400, detail="This approval token has already been used.")

    expires_at = doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if utc_now() > expires_at:
        raise HTTPException(status_code=400, detail="This approval token has expired.")

    if current_student_id and doc["seller_student_id"] != current_student_id:
        raise HTTPException(
            status_code=403,
            detail="Only the owning seller student can approve or reject this request.",
        )
    return doc


def mark_token_pair_used(entity_type: str, entity_id: str):
    """Once an order/exchange is decided, invalidate both its approve and reject tokens."""
    approval_tokens_col.update_many(
        {"entity_type": entity_type, "entity_id": entity_id, "used": False},
        {"$set": {"used": True, "used_at": utc_now()}},
    )
