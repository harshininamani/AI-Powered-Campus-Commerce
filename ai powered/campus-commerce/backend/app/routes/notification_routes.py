"""Notifications, email delivery logs, and per-student dashboard summary."""

from fastapi import APIRouter, Depends
from pymongo import DESCENDING

from app.authentication.security import get_current_student
from app.database.mongo import (
    email_logs_col,
    exchange_requests_col,
    notifications_col,
    orders_col,
    products_col,
)

router = APIRouter(prefix="/api", tags=["Dashboard & Notifications"])


@router.get("/notifications")
def get_my_notifications(current_student: dict = Depends(get_current_student)):
    sid = current_student["student_id"]
    docs = list(
        notifications_col.find({"student_id": sid}, {"_id": 0}).sort("created_at", DESCENDING).limit(40)
    )
    unread_count = sum(1 for n in docs if not n.get("read_status"))
    return {"notifications": docs, "unread_count": unread_count}


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_student: dict = Depends(get_current_student),
):
    notifications_col.update_one(
        {"notification_id": notification_id, "student_id": current_student["student_id"]},
        {"$set": {"read_status": True}},
    )
    return {"message": "Marked as read."}


@router.get("/emails/logs")
def get_my_email_logs(current_student: dict = Depends(get_current_student)):
    sid = current_student["student_id"]
    logs = list(
        email_logs_col.find(
            {"$or": [{"sender_student_id": sid}, {"receiver_student_id": sid}]},
            {"_id": 0},
        )
        .sort("sent_at", DESCENDING)
        .limit(30)
    )
    return {"email_logs": logs}


@router.get("/dashboard/summary")
def dashboard_summary(current_student: dict = Depends(get_current_student)):
    sid = current_student["student_id"]
    total_uploaded = products_col.count_documents({"seller_student_id": sid})
    total_sold = products_col.count_documents(
        {"seller_student_id": sid, "availability_status": {"$in": ["SOLD", "EXCHANGED"]}}
    )
    my_purchase_requests = orders_col.count_documents({"buyer_student_id": sid})
    my_exchange_requests = exchange_requests_col.count_documents(
        {"$or": [{"requesting_student_id": sid}, {"owner_student_id": sid}]}
    )
    pending_approvals = orders_col.count_documents(
        {"seller_student_id": sid, "order_status": "PENDING"}
    ) + exchange_requests_col.count_documents(
        {"owner_student_id": sid, "exchange_status": "PENDING"}
    )
    approved_orders = orders_col.count_documents(
        {"buyer_student_id": sid, "order_status": "APPROVED"}
    )
    unread_notifications = notifications_col.count_documents(
        {"student_id": sid, "read_status": False}
    )

    return {
        "student": current_student,
        "metrics": {
            "total_uploaded": total_uploaded,
            "total_sold": total_sold,
            "my_purchase_requests": my_purchase_requests,
            "my_exchange_requests": my_exchange_requests,
            "pending_approvals": pending_approvals,
            "approved_orders": approved_orders,
            "unread_notifications": unread_notifications,
        },
    }
