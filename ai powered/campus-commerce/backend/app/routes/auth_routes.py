"""Module 1 & 2: Registration, Login, College/Email Verification, Role-based Access, and Profile Management."""

from datetime import timedelta
import os
import random
import re
import secrets
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pymongo.errors import DuplicateKeyError

from app.authentication.email_validator import validate_and_canonicalize_email
from app.authentication.security import create_access_token, get_current_student
from app.config import settings
from app.database.mongo import (
    approval_tokens_col,
    hash_password,
    students_col,
    utc_now,
    verify_password,
)
from app.email.mailer import (
    create_in_app_notification,
    mask_phone_number,
    send_phone_otp_sms,
    send_student_email,
)
from app.schemas.schemas import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    StudentLoginRequest,
    StudentProfileUpdateRequest,
    StudentRegisterRequest,
    VerifyEmailRequest,
)
from app.services.image_utils import resolve_image_extension
from app.services.user_csv_export import sync_users_csv

router = APIRouter(prefix="/api/auth", tags=["Module 1 & 2: Auth, Verification & Profile"])

COLLEGE_ID_REGEX = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,22}$")


def _public_user(user: dict) -> dict:
    return {
        "student_id": user["student_id"],
        "name": user["name"],
        "email": user["email"],
        "phone": user.get("phone", ""),
        "department": user.get("department", ""),
        "year": user.get("year", ""),
        "role": user.get("role", "student"),
        "is_verified": bool(user.get("is_verified", False)),
        "is_active": bool(user.get("is_active", True)),
        "profile_picture": user.get("profile_picture", ""),
        "interests": user.get("interests", []),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_student(payload: StudentRegisterRequest):
    sid = payload.student_id.strip().upper()
    if not COLLEGE_ID_REGEX.match(sid):
        raise HTTPException(
            status_code=400,
            detail="Invalid College ID format. Use 3-23 alphanumeric characters (e.g. KITS205 or STAFF12).",
        )

    try:
        email, canonical_email = validate_and_canonicalize_email(str(payload.email))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if students_col.find_one(
        {"$or": [{"student_id": sid}, {"email": email}, {"canonical_email": canonical_email}]}
    ):
        raise HTTPException(
            status_code=400,
            detail="Duplicate registration blocked: College ID or Email ID is already registered.",
        )

    verification_code = str(random.randint(100000, 999999))
    raw_role = (payload.role or "student").strip().lower()
    if raw_role == "user":
        role = "student"
    elif raw_role in ("student", "staff", "admin"):
        role = raw_role
    else:
        role = "student"
    doc = {
        "student_id": sid,
        "name": payload.name.strip(),
        "email": email,
        "canonical_email": canonical_email,
        "phone": payload.phone.strip(),
        "department": payload.department.strip(),
        "year": payload.year.strip(),
        "role": role,
        "is_verified": False,
        "verification_code": verification_code,
        "is_active": True,
        "profile_picture": "",
        "password_hash": hash_password(payload.password),
        "interests": ["Books", "Electronics", "Stationery"],
        "created_at": utc_now(),
    }
    try:
        students_col.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=400,
            detail="Duplicate registration blocked: College ID or Email ID is already registered.",
        )

    send_student_email(
        receiver_student_id=sid,
        email_type="NEW_STUDENT_REGISTRATION",
        subject="Verify Your Campus Commerce Account",
        plain_body=(
            f"Hello {doc['name']},\n\n"
            f"Your {role} account ({sid}) has been registered.\n"
            f"Official Email Verification Code: {verification_code}\n"
        ),
    )
    create_in_app_notification(
        sid,
        "VERIFY_EMAIL",
        f"Verify your college email & ID using code: {verification_code}",
    )

    token = create_access_token(sid, email, role=role)
    sync_users_csv()
    return {
        "access_token": token,
        "token_type": "bearer",
        "verification_code": verification_code,
        "student": _public_user(doc),
    }


@router.post("/login")
def login_student(payload: StudentLoginRequest):
    raw_identifier = payload.student_id.strip()
    if "@" in raw_identifier:
        student = students_col.find_one({"email": raw_identifier.lower()})
    else:
        student = students_col.find_one({"student_id": raw_identifier.upper()})

    if not student or not verify_password(payload.password, student["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid College ID / Email or password.",
        )

    if not student.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended by an administrator.",
        )

    role = student.get("role", "student")
    requested_role = (payload.role or "").strip().lower()
    if requested_role == "admin" and role not in ("admin", "staff"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is registered as a User, not an Admin. Select 'User' or register an Admin account.",
        )

    students_col.update_one(
        {"student_id": student["student_id"]},
        {"$set": {"last_login_at": utc_now()}, "$inc": {"login_count": 1}},
    )
    sync_users_csv()

    token = create_access_token(student["student_id"], student["email"], role=role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "student": _public_user(student),
    }


@router.post("/staff-login")
def login_staff_or_admin(payload: StudentLoginRequest):
    """Dedicated login endpoint for Staff/Admin Dashboard; strictly blocks students."""
    raw_identifier = payload.student_id.strip()
    if "@" in raw_identifier:
        student = students_col.find_one({"email": raw_identifier.lower()})
    else:
        student = students_col.find_one({"student_id": raw_identifier.upper()})

    if not student or not verify_password(payload.password, student["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Staff / Admin ID, Email, or password.",
        )

    if not student.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended by an administrator.",
        )

    role = student.get("role", "student")
    if role not in ("staff", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Student accounts cannot sign in to the Admin Dashboard. Only Staff or Admin accounts are allowed.",
        )

    students_col.update_one(
        {"student_id": student["student_id"]},
        {"$set": {"last_login_at": utc_now()}, "$inc": {"login_count": 1}},
    )
    sync_users_csv()

    token = create_access_token(student["student_id"], student["email"], role=role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "student": _public_user(student),
    }


@router.post("/verify-email")
def verify_official_email(
    payload: VerifyEmailRequest,
    current_user: dict = Depends(get_current_student),
):
    user = students_col.find_one({"student_id": current_user["student_id"]})
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    if user.get("is_verified"):
        return {"message": "Your College ID and official email are already verified.", "student": _public_user(user)}
    if payload.code.strip() != str(user.get("verification_code", "")):
        raise HTTPException(status_code=400, detail="Invalid verification code. Please try again.")

    students_col.update_one(
        {"student_id": user["student_id"]},
        {"$set": {"is_verified": True, "verification_code": "VERIFIED"}},
    )
    updated = students_col.find_one({"student_id": user["student_id"]})
    sync_users_csv()
    create_in_app_notification(
        user["student_id"],
        "VERIFIED",
        "College ID & Official Email verification complete!",
    )
    return {
        "message": "College ID and official email verified successfully!",
        "student": _public_user(updated),
    }


@router.post("/resend-verification")
def resend_verification(current_user: dict = Depends(get_current_student)):
    user = students_col.find_one({"student_id": current_user["student_id"]})
    if user.get("is_verified"):
        return {"message": "Already verified.", "verification_code": "VERIFIED"}
    new_code = str(random.randint(100000, 999999))
    students_col.update_one(
        {"student_id": user["student_id"]},
        {"$set": {"verification_code": new_code}},
    )
    send_student_email(
        receiver_student_id=user["student_id"],
        email_type="EMAIL_VERIFICATION",
        subject="Campus Commerce Verification Code",
        plain_body=f"Your verification code is: {new_code}",
    )
    return {"message": "Verification code sent.", "verification_code": new_code}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    email = payload.email.strip().lower()
    student = students_col.find_one({"email": email})
    if not student:
        raise HTTPException(status_code=404, detail="No registered account found with this email.")

    now = utc_now()
    # Invalidate older unused password-reset OTPs for this account
    approval_tokens_col.update_many(
        {"entity_type": "password_reset", "entity_id": student["student_id"], "used": False},
        {"$set": {"used": True}},
    )

    otp = str(random.randint(100000, 999999))
    approval_tokens_col.insert_one(
        {
            "token": f"{student['student_id']}:{otp}:{secrets.token_hex(4)}",
            "otp": otp,
            "email": email,
            "entity_type": "password_reset",
            "entity_id": student["student_id"],
            "seller_student_id": student["student_id"],
            "intended_action": "RESET_PASSWORD",
            "attempts": 0,
            "used": False,
            "created_at": now,
            "expires_at": now + timedelta(minutes=10),
        }
    )

    sms_result = send_phone_otp_sms(
        phone=student.get("phone", ""),
        otp=otp,
        student_name=student["name"],
        student_id=student["student_id"],
    )
    email_result = send_student_email(
        receiver_student_id=student["student_id"],
        email_type="PASSWORD_RESET_OTP",
        subject="Campus Commerce — Password Reset OTP",
        plain_body=(
            f"Hello {student['name']},\n\n"
            f"Your 6-digit password reset OTP is: {otp}\n"
            f"This OTP is valid for 10 minutes. Do not share it with anyone.\n"
        ),
    )

    masked_phone = sms_result.get("masked_phone") or mask_phone_number(student.get("phone", ""))
    sms_sent = str(sms_result.get("delivery_status", "")).startswith("SENT_")
    email_sent = email_result.get("delivery_status") == "SENT_SMTP"

    response = {
        "message": f"6-digit OTP generated for {email} (registered phone {masked_phone}).",
        "email": email,
        "masked_phone": masked_phone,
        "sms_delivery": sms_result.get("delivery_status"),
        "email_delivery": email_result.get("delivery_status"),
        "expires_minutes": 10,
    }
    if not sms_sent and not email_sent:
        response["demo_otp"] = otp
    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="New password and confirm password do not match.")

    submitted_otp = (payload.otp or payload.token or "").strip()
    if not submitted_otp:
        raise HTTPException(status_code=400, detail="Please enter the 6-digit OTP.")

    query = {"entity_type": "password_reset", "used": False}
    if payload.email:
        query["email"] = str(payload.email).strip().lower()
    else:
        query["$or"] = [{"otp": submitted_otp}, {"token": submitted_otp}]

    token_doc = approval_tokens_col.find_one(query, sort=[("created_at", -1)])
    if not token_doc:
        raise HTTPException(status_code=400, detail="No active OTP found. Please request a new OTP.")

    expires_at = token_doc["expires_at"]
    if expires_at.tzinfo is None:
        from datetime import timezone
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if utc_now() > expires_at:
        approval_tokens_col.update_one({"_id": token_doc["_id"]}, {"$set": {"used": True}})
        raise HTTPException(status_code=400, detail="This OTP has expired. Please request a new OTP.")

    if submitted_otp not in (token_doc.get("otp"), token_doc.get("token")):
        attempts = int(token_doc.get("attempts", 0)) + 1
        updates = {"attempts": attempts}
        if attempts >= 5:
            updates["used"] = True
        approval_tokens_col.update_one({"_id": token_doc["_id"]}, {"$set": updates})
        if attempts >= 5:
            raise HTTPException(status_code=400, detail="Too many incorrect OTP attempts. Please request a new OTP.")
        raise HTTPException(status_code=400, detail=f"Incorrect OTP. {5 - attempts} attempt(s) remaining.")

    student_id = token_doc["entity_id"]
    students_col.update_one(
        {"student_id": student_id},
        {"$set": {"password_hash": hash_password(payload.new_password)}},
    )
    approval_tokens_col.update_one(
        {"_id": token_doc["_id"]},
        {"$set": {"used": True, "used_at": utc_now()}},
    )

    student = students_col.find_one({"student_id": student_id})
    access_token = create_access_token(
        student["student_id"], student["email"], role=student.get("role", "student")
    )
    return {
        "message": "Password updated successfully.",
        "access_token": access_token,
        "token_type": "bearer",
        "student": _public_user(student),
    }


@router.get("/me")
def get_my_profile(current_student: dict = Depends(get_current_student)):
    return {"student": _public_user(current_student)}


@router.put("/profile")
def update_my_profile(
    payload: StudentProfileUpdateRequest,
    current_student: dict = Depends(get_current_student),
):
    updates = {}
    if payload.name is not None and payload.name.strip():
        updates["name"] = payload.name.strip()
    if payload.phone is not None and payload.phone.strip():
        updates["phone"] = payload.phone.strip()
    if payload.department is not None and payload.department.strip():
        updates["department"] = payload.department.strip()
    if payload.year is not None and payload.year.strip():
        updates["year"] = payload.year.strip()
    if payload.interests is not None:
        updates["interests"] = payload.interests

    if updates:
        students_col.update_one(
            {"student_id": current_student["student_id"]}, {"$set": updates}
        )

    updated = students_col.find_one({"student_id": current_student["student_id"]})
    sync_users_csv()
    return {"message": "Profile updated successfully.", "student": _public_user(updated)}


@router.post("/profile-picture")
async def upload_profile_picture(
    image: UploadFile = File(...),
    current_student: dict = Depends(get_current_student),
):
    content = await image.read()
    ext = resolve_image_extension(image.filename, image.content_type, content)

    avatar_dir = os.path.join(settings.UPLOAD_DIR, "avatars")
    os.makedirs(avatar_dir, exist_ok=True)
    filename = f"{current_student['student_id'].lower()}_{uuid.uuid4().hex[:8]}{ext}"
    save_path = os.path.join(avatar_dir, filename)
    with open(save_path, "wb") as f:
        f.write(content)

    picture_url = f"/uploads/avatars/{filename}"
    students_col.update_one(
        {"student_id": current_student["student_id"]},
        {"$set": {"profile_picture": picture_url}},
    )
    updated = students_col.find_one({"student_id": current_student["student_id"]})
    return {
        "message": "Profile picture updated!",
        "profile_picture": picture_url,
        "student": _public_user(updated),
    }


@router.post("/logout")
def logout_student(current_student: dict = Depends(get_current_student)):
    return {"message": f"Logged out {current_student['student_id']}."}
