"""Pydantic schemas for Campus Commerce FastAPI endpoints."""

from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class StudentRegisterRequest(BaseModel):
    student_id: str = Field(..., min_length=3, max_length=24)
    name: str = Field(..., min_length=2, max_length=80)
    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=15)
    department: str = Field(..., min_length=2, max_length=40)
    year: str = Field(..., min_length=1, max_length=20)
    role: str = Field(default="student", pattern="^(student|user|staff|admin)$")
    password: str = Field(..., min_length=6, max_length=100)


class VerifyEmailRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=12)


class StudentLoginRequest(BaseModel):
    student_id: str
    password: str
    role: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: Optional[EmailStr] = None
    otp: Optional[str] = None
    token: Optional[str] = None
    new_password: str = Field(..., min_length=6, max_length=100)
    confirm_password: str = Field(..., min_length=6, max_length=100)


class StudentProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    year: Optional[str] = None
    interests: Optional[List[str]] = None


class PricePredictRequest(BaseModel):
    category: str
    condition: str
    original_price: float = Field(..., gt=0)
    product_age_months: int = Field(default=6, ge=0, le=120)
    usage_level: str = "Moderate"
    demand_level: str = "High"
    brand: str = "Generic"
    expected_price: Optional[float] = None
    product_name: Optional[str] = None


class OrderReturnExchangeRequest(BaseModel):
    action: str = Field(..., pattern="^(Return|Exchange)$")
    reason: str = Field(..., min_length=4, max_length=400)


class ProductUpdateRequest(BaseModel):
    product_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    category: Optional[str] = None
    brand: Optional[str] = None
    condition: Optional[str] = None
    original_price: Optional[float] = Field(default=None, gt=0)
    expected_price: Optional[float] = Field(default=None, gt=0)
    product_age_months: Optional[int] = Field(default=None, ge=0, le=120)
    listing_type: Optional[str] = Field(default=None, pattern="^(Sell|Exchange|Rent)$")
    description: Optional[str] = None
    availability_status: Optional[str] = Field(default=None, pattern="^(AVAILABLE|SOLD|RENTED|EXCHANGED)$")


class ProductDescriptionRequest(BaseModel):
    product_name: str
    category: str
    condition: str
    usage_level: str = "Moderate"


class OrderCreateRequest(BaseModel):
    product_id: str
    rental_period: Optional[str] = None


class ReviewCreateRequest(BaseModel):
    product_id: Optional[str] = None
    transaction_type: str = Field(default="Buy", pattern="^(Buy|Sell|Exchange|Rent|Platform)$")
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=3, max_length=1000)


class ComplaintCreateRequest(BaseModel):
    target_type: str = Field(default="general", pattern="^(general|product|user|order)$")
    target_id: Optional[str] = "general"
    subject: str = Field(..., min_length=3, max_length=140)
    description: str = Field(..., min_length=5, max_length=1000)


class ComplaintUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(Open|Under Review|Resolved|Dismissed)$")
    admin_note: Optional[str] = ""


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)


class OrderDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(APPROVE|REJECT)$")


class TokenDecisionRequest(BaseModel):
    token: str
    decision: Optional[str] = Field(default=None, pattern="^(APPROVE|REJECT)$")


class ExchangeCreateRequest(BaseModel):
    requested_product_id: str
    offered_product_id: str
    message: Optional[str] = ""


class ExchangeDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(APPROVE|REJECT)$")
