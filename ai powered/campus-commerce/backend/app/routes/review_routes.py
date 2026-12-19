"""Module 7: Product Ratings, User Reviews, Feedback, Complaints & Problematic Content Reports."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING

from app.authentication.security import get_current_student
from app.database.mongo import complaints_col, products_col, reviews_col, utc_now
from app.schemas.schemas import ComplaintCreateRequest, ReviewCreateRequest

router = APIRouter(prefix="/api", tags=["Module 7: Reviews, Ratings & Complaints"])


@router.get("/reviews")
def list_reviews(product_id: str | None = Query(default=None)):
    filt = {"product_id": product_id} if product_id else {}
    docs = list(reviews_col.find(filt, {"_id": 0}).sort("created_at", DESCENDING).limit(100))
    total = len(docs)
    avg_rating = round(sum(r["rating"] for r in docs) / total, 1) if total else 0.0
    distribution = []
    for star in [5, 4, 3, 2, 1]:
        cnt = sum(1 for r in docs if int(r.get("rating", 0)) == star)
        pct = int(round((cnt / total) * 100)) if total else 0
        distribution.append({"star": star, "count": cnt, "pct": pct})
    return {
        "reviews": docs,
        "total": total,
        "avg_rating": avg_rating,
        "distribution": distribution,
    }


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
def submit_review(
    payload: ReviewCreateRequest,
    current_user: dict = Depends(get_current_student),
):
    product = None
    if payload.product_id:
        product = products_col.find_one({"product_id": payload.product_id})
        if not product:
            raise HTTPException(status_code=404, detail="Referenced product not found.")

    doc = {
        "review_id": f"REV-{uuid.uuid4().hex[:8].upper()}",
        "product_id": product["product_id"] if product else "PLATFORM",
        "product_name": product["product_name"] if product else "Campus Commerce Platform",
        "seller_student_id": product["seller_student_id"] if product else "SYSTEM",
        "reviewer_student_id": current_user["student_id"],
        "reviewer_name": current_user["name"],
        "transaction_type": payload.transaction_type,
        "rating": payload.rating,
        "comment": payload.comment.strip(),
        "created_at": utc_now(),
    }
    reviews_col.insert_one(doc)
    doc.pop("_id", None)
    return {"message": "Review submitted successfully!", "review": doc}


@router.get("/complaints/my")
def my_complaints(current_user: dict = Depends(get_current_student)):
    docs = list(
        complaints_col.find({"reporter_student_id": current_user["student_id"]}, {"_id": 0}).sort(
            "created_at", DESCENDING
        )
    )
    return {"complaints": docs}


@router.post("/complaints", status_code=status.HTTP_201_CREATED)
def submit_complaint(
    payload: ComplaintCreateRequest,
    current_user: dict = Depends(get_current_student),
):
    complaint_id = f"CMP-{uuid.uuid4().hex[:8].upper()}"
    doc = {
        "complaint_id": complaint_id,
        "reporter_student_id": current_user["student_id"],
        "reporter_name": current_user["name"],
        "target_type": payload.target_type,
        "target_id": (payload.target_id or "general").strip(),
        "subject": payload.subject.strip(),
        "description": payload.description.strip(),
        "status": "Open",
        "admin_note": "",
        "created_at": utc_now(),
    }
    complaints_col.insert_one(doc)

    if payload.target_type == "product" and payload.target_id:
        products_col.update_one(
            {"product_id": payload.target_id},
            {"$set": {"is_reported": True, "report_reason": payload.subject.strip()}},
        )

    doc.pop("_id", None)
    return {"message": "Complaint / report submitted to Campus Admin.", "complaint": doc}
