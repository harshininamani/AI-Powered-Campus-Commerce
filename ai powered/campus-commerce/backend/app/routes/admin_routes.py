"""Module 8: Admin Management (Users, Products, Transactions, Complaints, Reported Content)."""

from fastapi import APIRouter, Depends, HTTPException
from pymongo import DESCENDING

from app.authentication.security import require_admin
from app.database.mongo import (
    complaints_col,
    email_logs_col,
    exchange_requests_col,
    orders_col,
    products_col,
    reviews_col,
    search_history_col,
    students_col,
)
from app.schemas.schemas import ComplaintUpdateRequest

router = APIRouter(prefix="/api/admin", tags=["Module 8: Admin Management"])


def _ts_key(dt):
    if dt is None:
        return ""
    return dt.isoformat() if hasattr(dt, "isoformat") else str(dt)


@router.get("/overview")
def admin_overview(admin_user: dict = Depends(require_admin)):
    users = list(students_col.find({"student_id": {"$ne": "ADMIN001"}}, {"_id": 0, "password_hash": 0}).sort("created_at", DESCENDING))
    products = list(products_col.find({}, {"_id": 0}).sort("created_at", DESCENDING))
    orders = list(orders_col.find({}, {"_id": 0}).sort("order_date", DESCENDING))
    exchanges = list(exchange_requests_col.find({}, {"_id": 0}).sort("created_at", DESCENDING))
    complaints = list(complaints_col.find({}, {"_id": 0}).sort("created_at", DESCENDING))
    reviews = list(reviews_col.find({}, {"_id": 0}).sort("created_at", DESCENDING))
    email_logs = list(email_logs_col.find({}, {"_id": 0}).sort("sent_at", DESCENDING).limit(50))
    recent_searches = list(search_history_col.find({}, {"_id": 0}).sort("created_at", DESCENDING).limit(30))

    active_products = [p for p in products if not p.get("is_removed")]
    reported_products = [p for p in active_products if p.get("is_reported")]

    prod_price_map = {p["product_id"]: float(p.get("expected_price") or 0) for p in products}
    total_sales_amount = sum(
        prod_price_map.get(o.get("product_id"), 0.0)
        for o in orders
        if o.get("order_status") == "APPROVED"
    )
    # Include sold starter items if not linked to an order record yet
    sold_pids_in_orders = {o.get("product_id") for o in orders if o.get("order_status") == "APPROVED"}
    for p in active_products:
        if p.get("availability_status") in ("SOLD", "RENTED") and p["product_id"] not in sold_pids_in_orders:
            total_sales_amount += float(p.get("expected_price") or 0)

    category_breakdown = {}
    for p in active_products:
        cat = p.get("category", "Others")
        category_breakdown[cat] = category_breakdown.get(cat, 0) + 1

    # Unified Live Activity Feed of everything happening on the platform
    activity_feed = []
    for u in users[:15]:
        activity_feed.append({
            "type": "USER_REGISTERED",
            "title": f"Account registered: {u['name']} ({u['student_id']})",
            "detail": f"{u.get('role', 'student').title()} • {u['email']}",
            "timestamp": _ts_key(u.get("created_at")),
        })
    for p in products[:20]:
        activity_feed.append({
            "type": "PRODUCT_LISTED",
            "title": f"Product listed: {p['product_name']} (₹{int(float(p.get('expected_price') or 0))})",
            "detail": f"Seller: {p['seller_student_id']} • {p['category']} • {p['listing_type']} • {p['availability_status']}",
            "timestamp": _ts_key(p.get("created_at")),
        })
    for o in orders[:20]:
        activity_feed.append({
            "type": f"ORDER_{o['order_status']}",
            "title": f"Order {o['order_id']} ({o.get('transaction_type', 'Buy')}): {o['order_status']}",
            "detail": f"Buyer: {o['buyer_student_id']} → Seller: {o['seller_student_id']} (Product {o['product_id']})",
            "timestamp": _ts_key(o.get("seller_response_date") or o.get("order_date")),
        })
    for ex in exchanges[:15]:
        activity_feed.append({
            "type": f"EXCHANGE_{ex['exchange_status']}",
            "title": f"Exchange {ex['exchange_id']}: {ex['exchange_status']}",
            "detail": f"{ex['requesting_student_id']} offered {ex['offered_product_id']} for {ex['requested_product_id']}",
            "timestamp": _ts_key(ex.get("responded_at") or ex.get("created_at")),
        })
    for r in reviews[:15]:
        activity_feed.append({
            "type": "REVIEW_POSTED",
            "title": f"{r['rating']}★ review on {r['product_name']}",
            "detail": f"By {r['reviewer_name']} ({r['transaction_type']}): {r['comment'][:80]}",
            "timestamp": _ts_key(r.get("created_at")),
        })
    for c in complaints[:15]:
        activity_feed.append({
            "type": f"COMPLAINT_{c['status'].upper()}",
            "title": f"Complaint: {c['subject']}",
            "detail": f"By {c['reporter_name']} • Target: {c['target_type']} ({c['target_id']})",
            "timestamp": _ts_key(c.get("created_at")),
        })
    for e in email_logs[:15]:
        activity_feed.append({
            "type": "EMAIL_LOG",
            "title": f"Email ({e['email_type']}): {e['delivery_status']}",
            "detail": f"To: {e.get('receiver_email') or e.get('receiver_student_id')} — {e.get('subject', '')}",
            "timestamp": _ts_key(e.get("sent_at")),
        })

    activity_feed.sort(key=lambda item: item["timestamp"], reverse=True)

    verified_users = sum(1 for u in users if u.get("is_verified"))
    unverified_users = len(users) - verified_users
    suspended_users = sum(1 for u in users if not u.get("is_active", True))
    open_complaints = sum(1 for c in complaints if c.get("status") != "Resolved")
    resolved_complaints = sum(1 for c in complaints if c.get("status") == "Resolved")

    return {
        "kpis": {
            "total_users": len(users),
            "total_listings": len(active_products),
            "total_orders": len(orders),
            "total_exchanges": len(exchanges),
            "total_complaints": len(complaints),
            "reported_listings": len(reported_products),
            "total_reviews": len(reviews),
            "total_emails": len(email_logs),
            "total_searches": len(recent_searches),
            "total_sales_amount": int(round(total_sales_amount)),
        },
        "security_summary": {
            "verified_users": verified_users,
            "unverified_users": unverified_users,
            "suspended_users": suspended_users,
            "open_complaints": open_complaints,
            "resolved_complaints": resolved_complaints,
            "reported_listings": len(reported_products),
        },
        "category_breakdown": category_breakdown,
        "users": users,
        "products": products,
        "reported_products": reported_products,
        "orders": orders,
        "exchanges": exchanges,
        "complaints": complaints,
        "reviews": reviews,
        "email_logs": email_logs,
        "recent_searches": recent_searches,
        "activity_feed": activity_feed[:35],
    }


@router.post("/users/{student_id}/toggle-active")
def toggle_user_active(student_id: str, admin_user: dict = Depends(require_admin)):
    user = students_col.find_one({"student_id": student_id})
    if not user or user.get("role") == "admin":
        raise HTTPException(status_code=404, detail="Campus user not found.")
    new_state = not bool(user.get("is_active", True))
    students_col.update_one({"student_id": student_id}, {"$set": {"is_active": new_state}})
    return {"message": f"User {student_id} {'activated' if new_state else 'suspended'}.", "is_active": new_state}


@router.post("/users/{student_id}/verify")
def admin_verify_user(student_id: str, admin_user: dict = Depends(require_admin)):
    user = students_col.find_one({"student_id": student_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    students_col.update_one(
        {"student_id": student_id},
        {"$set": {"is_verified": True, "verification_code": "VERIFIED"}},
    )
    return {"message": f"User {student_id} verified by Admin."}


@router.post("/users/{student_id}/toggle-role")
def admin_toggle_role(student_id: str, admin_user: dict = Depends(require_admin)):
    if student_id == "ADMIN001" or student_id == admin_user.get("student_id"):
        raise HTTPException(status_code=400, detail="Cannot change role of primary or current admin.")
    user = students_col.find_one({"student_id": student_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    new_role = "student" if user.get("role") == "admin" else "admin"
    students_col.update_one({"student_id": student_id}, {"$set": {"role": new_role}})
    return {"message": f"User {student_id} role updated to '{new_role}'.", "role": new_role}


@router.post("/products/{product_id}/action")
def admin_product_action(product_id: str, action: str, admin_user: dict = Depends(require_admin)):
    product = products_col.find_one({"product_id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    if action == "remove":
        products_col.update_one({"product_id": product_id}, {"$set": {"is_removed": True, "availability_status": "REMOVED"}})
        return {"message": f"Listing {product_id} removed."}
    if action == "restore":
        products_col.update_one({"product_id": product_id}, {"$set": {"is_removed": False, "availability_status": "AVAILABLE"}})
        return {"message": f"Listing {product_id} restored."}
    if action == "clear_report":
        products_col.update_one({"product_id": product_id}, {"$set": {"is_reported": False, "report_reason": ""}})
        return {"message": f"Report flag cleared on {product_id}."}
    raise HTTPException(status_code=400, detail="Unsupported action. Use 'remove', 'restore', or 'clear_report'.")


@router.put("/complaints/{complaint_id}")
def admin_update_complaint(
    complaint_id: str,
    payload: ComplaintUpdateRequest,
    admin_user: dict = Depends(require_admin),
):
    comp = complaints_col.find_one({"complaint_id": complaint_id})
    if not comp:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    complaints_col.update_one(
        {"complaint_id": complaint_id},
        {"$set": {"status": payload.status, "admin_note": (payload.admin_note or "").strip()}},
    )
    return {"message": f"Complaint {complaint_id} updated to {payload.status}."}
