"""Module 6: AI Trust Analytics & Smart Campus Assistant endpoints."""

from fastapi import APIRouter, Depends
from pymongo import DESCENDING

from app.ai.insights import analyze_user_trust, answer_campus_assistant
from app.authentication.security import get_current_student
from app.database.mongo import (
    complaints_col,
    orders_col,
    products_col,
    reviews_col,
    students_col,
)
from app.schemas.schemas import ChatMessageRequest

router = APIRouter(prefix="/api/ai", tags=["Module 6: AI Trust & Smart Assistant"])


@router.get("/trust-analytics")
def get_trust_analytics(current_student: dict = Depends(get_current_student)):
    users = list(students_col.find({"role": {"$ne": "admin"}}, {"_id": 0, "password_hash": 0}).limit(20))
    reports = []
    for u in users:
        sid = u["student_id"]
        listings = list(products_col.find({"seller_student_id": sid, "is_removed": {"$ne": True}}))
        seller_orders = list(orders_col.find({"seller_student_id": sid}))
        buyer_orders = list(orders_col.find({"buyer_student_id": sid}))
        user_reviews = list(reviews_col.find({"seller_student_id": sid}))
        user_complaints = list(complaints_col.find({"target_id": sid}))
        reports.append(
            analyze_user_trust(u, listings, seller_orders, buyer_orders, user_reviews, user_complaints)
        )
    reports.sort(key=lambda r: r["trust_score"], reverse=True)
    return {"trust_reports": reports}


@router.post("/chat")
def smart_assistant_chat(
    payload: ChatMessageRequest,
    current_student: dict = Depends(get_current_student),
):
    products = list(
        products_col.find({"is_removed": {"$ne": True}})
        .sort("created_at", DESCENDING)
        .limit(80)
    )
    return answer_campus_assistant(payload.message, products)
