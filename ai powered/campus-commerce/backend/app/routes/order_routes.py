"""Order creation, dynamic seller email notification, secure token approval, and privacy-gated contact reveal."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING

from app.authentication.security import (
    create_approval_token,
    get_current_student,
    mark_token_pair_used,
    validate_approval_token,
)
from app.database.mongo import orders_col, products_col, students_col, utc_now
from app.email.mailer import (
    create_in_app_notification,
    send_order_request_email,
    send_student_email,
)
from app.schemas.schemas import (
    OrderCreateRequest,
    OrderDecisionRequest,
    OrderReturnExchangeRequest,
    TokenDecisionRequest,
)

router = APIRouter(prefix="/api/orders", tags=["Orders & Seller Approval"])


def _serialize_order_for_user(order: dict, viewer_student_id: str) -> dict:
    """Enforce privacy rule: Seller's phone/contact is ONLY visible AFTER seller approves AND only to authorized buyer/seller."""
    doc = dict(order)
    doc.pop("_id", None)

    is_buyer = doc["buyer_student_id"] == viewer_student_id
    is_seller = doc["seller_student_id"] == viewer_student_id
    if not (is_buyer or is_seller):
        raise HTTPException(status_code=403, detail="Not authorized to view this order.")

    product = products_col.find_one({"product_id": doc["product_id"]}, {"_id": 0})
    buyer = students_col.find_one(
        {"student_id": doc["buyer_student_id"]},
        {"_id": 0, "student_id": 1, "name": 1, "email": 1, "department": 1, "year": 1, "phone": 1},
    )
    seller = students_col.find_one(
        {"student_id": doc["seller_student_id"]},
        {"_id": 0, "student_id": 1, "name": 1, "email": 1, "department": 1, "year": 1, "phone": 1},
    )

    doc["product"] = product
    doc["buyer_name"] = buyer["name"] if buyer else doc["buyer_student_id"]
    doc["seller_name"] = seller["name"] if seller else doc["seller_student_id"]

    # Privacy gate: never expose seller mobile/contact or store catalog unlock before APPROVED
    if doc["order_status"] == "APPROVED" and seller:
        doc["seller_contact"] = {
            "name": seller["name"],
            "student_id": seller["student_id"],
            "phone": seller["phone"],
            "email": seller["email"],
            "department": seller.get("department", ""),
            "year": seller.get("year", ""),
            "message": "Your order request has been approved! The seller is available. You can now contact the seller using the details below.",
        }
        other_items = list(
            products_col.find(
                {
                    "seller_student_id": seller["student_id"],
                    "product_id": {"$ne": doc["product_id"]},
                    "is_removed": {"$ne": True},
                    "availability_status": "AVAILABLE",
                },
                {"_id": 0},
            ).limit(6)
        )
        doc["seller_products"] = other_items
    else:
        doc["seller_contact"] = None
        doc["seller_products"] = []

    # For seller convenience, include buyer contact once order exists
    if is_seller and buyer:
        doc["buyer_contact"] = {
            "name": buyer["name"],
            "student_id": buyer["student_id"],
            "email": buyer["email"],
            "department": buyer.get("department", ""),
        }
    return doc


def _apply_order_decision(order: dict, decision: str) -> dict:
    if order["order_status"] != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Order {order['order_id']} is already {order['order_status']}.",
        )

    now = utc_now()
    new_status = "APPROVED" if decision == "APPROVE" else "REJECTED"
    orders_col.update_one(
        {"order_id": order["order_id"]},
        {"$set": {"order_status": new_status, "seller_response_date": now}},
    )
    mark_token_pair_used("order", order["order_id"])

    product = products_col.find_one({"product_id": order["product_id"]})
    seller = students_col.find_one({"student_id": order["seller_student_id"]})
    buyer = students_col.find_one({"student_id": order["buyer_student_id"]})

    if new_status == "APPROVED":
        target_availability = "RENTED" if order.get("transaction_type") == "Rent" else "SOLD"
        products_col.update_one(
            {"product_id": order["product_id"]},
            {"$set": {"availability_status": target_availability}},
        )
        create_in_app_notification(
            order["buyer_student_id"],
            "ORDER_APPROVED",
            f"Approved & Ready to Sell! {seller['name']} approved your order {order['order_id']} for '{product['product_name']}'. Contact details unlocked.",
        )
        plain_approved = (
            f"Hello {buyer['name']},\n\n"
            f"Good news! {seller['name']} has APPROVED your request and is READY TO SELL.\n"
            f"Product: {product['product_name']} (₹{int(float(product.get('expected_price') or 0))})\n"
            f"Order ID: {order['order_id']}\n\n"
            f"Owner Contact Details:\n"
            f"Name: {seller['name']}\n"
            f"Student ID: {seller['student_id']}\n"
            f"Contact Number: {seller['phone']}\n"
            f"Email: {seller['email']}\n"
            f"Department: {seller.get('department', '')} ({seller.get('year', '')})\n\n"
            f"You can also view these details directly on your Campus Commerce Dashboard."
        )
        html_approved = f"""
        <div style="font-family:Segoe UI,sans-serif;max-width:560px;margin:auto;border:1px solid #bbf7d0;border-radius:12px;overflow:hidden;">
          <div style="background:#15803d;color:#ffffff;padding:18px 24px;">
            <h2 style="margin:0;">Approved & Ready to Sell — Campus Commerce</h2>
          </div>
          <div style="padding:22px 24px;color:#1e293b;">
            <p>Hello <strong>{buyer['name']}</strong>,</p>
            <p><strong>{seller['name']}</strong> approved your order request and is <strong>Ready to Sell</strong>!</p>
            <table style="width:100%;border-collapse:collapse;margin:14px 0;background:#f0fdf4;border-radius:8px;">
              <tr><td style="padding:8px 12px;"><strong>Product:</strong></td><td style="padding:8px 12px;">{product['product_name']}</td></tr>
              <tr><td style="padding:8px 12px;"><strong>Order ID:</strong></td><td style="padding:8px 12px;">{order['order_id']}</td></tr>
              <tr><td style="padding:8px 12px;"><strong>Owner Name:</strong></td><td style="padding:8px 12px;">{seller['name']} ({seller['student_id']})</td></tr>
              <tr><td style="padding:8px 12px;"><strong>Contact Number:</strong></td><td style="padding:8px 12px;"><strong>{seller['phone']}</strong></td></tr>
              <tr><td style="padding:8px 12px;"><strong>Owner Email:</strong></td><td style="padding:8px 12px;">{seller['email']}</td></tr>
            </table>
            <p>Open your Campus Commerce Home Dashboard to view owner details and coordinate campus pickup.</p>
          </div>
        </div>
        """
        send_student_email(
            receiver_student_id=order["buyer_student_id"],
            sender_student_id=order["seller_student_id"],
            email_type="SELLER_APPROVAL",
            subject=f"Approved & Ready to Sell: {product['product_name']} ({order['order_id']})",
            plain_body=plain_approved,
            html_body=html_approved,
        )
    else:
        products_col.update_one(
            {"product_id": order["product_id"]},
            {"$set": {"availability_status": "AVAILABLE"}},
        )
        create_in_app_notification(
            order["buyer_student_id"],
            "ORDER_REJECTED",
            f"Order {order['order_id']} for '{product['product_name']}' was declined by {seller['name']}.",
        )
        send_student_email(
            receiver_student_id=order["buyer_student_id"],
            sender_student_id=order["seller_student_id"],
            email_type="SELLER_REJECTION",
            subject=f"Order Update: {product['product_name']} ({order['order_id']})",
            plain_body=(
                f"Hello {buyer['name']},\n\n"
                f"Unfortunately, {seller['name']} rejected order request {order['order_id']} for '{product['product_name']}'.\n"
                f"You can browse other similar campus listings on the marketplace."
            ),
        )

    updated = orders_col.find_one({"order_id": order["order_id"]})
    return updated


@router.post("", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreateRequest,
    current_student: dict = Depends(get_current_student),
):
    product = products_col.find_one({"product_id": payload.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    if product.get("availability_status") != "AVAILABLE":
        raise HTTPException(status_code=400, detail="This product is no longer available.")
    if product["seller_student_id"] == current_student["student_id"]:
        raise HTTPException(status_code=400, detail="You cannot buy your own listing.")

    seller = students_col.find_one({"student_id": product["seller_student_id"]})
    if not seller:
        raise HTTPException(status_code=404, detail="Seller student record not found.")

    tx_type = "Rent" if product.get("listing_type") == "Rent" else "Buy"
    rental_period = (payload.rental_period or "").strip() or None
    if tx_type == "Rent" and not rental_period:
        rental_period = "1 Week"

    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    now = utc_now()
    order_doc = {
        "order_id": order_id,
        "buyer_student_id": current_student["student_id"],
        "seller_student_id": seller["student_id"],
        "product_id": product["product_id"],
        "category": product.get("category", "Others"),
        "transaction_type": tx_type,
        "rental_period": rental_period,
        "order_status": "PENDING",
        "order_date": now,
        "seller_response_date": None,
    }
    orders_col.insert_one(order_doc)
    products_col.update_one(
        {"product_id": product["product_id"]},
        {"$set": {"availability_status": "PENDING_APPROVAL"}},
    )

    approve_token = create_approval_token("order", order_id, seller["student_id"], "APPROVE")
    reject_token = create_approval_token("order", order_id, seller["student_id"], "REJECT")

    email_log = send_order_request_email(
        seller=seller,
        buyer=current_student,
        product=product,
        order_id=order_id,
        approve_token=approve_token,
        reject_token=reject_token,
    )
    create_in_app_notification(
        seller["student_id"],
        "NEW_ORDER_REQUEST",
        f"{current_student['name']} ({current_student['student_id']}) requested to buy '{product['product_name']}' ({order_id}).",
    )

    return {
        "message": f"Order {order_id} placed! Notification sent to seller {seller['name']}.",
        "order": _serialize_order_for_user(order_doc, current_student["student_id"]),
        "email_log": email_log,
        "approval_tokens": {"approve_token": approve_token, "reject_token": reject_token},
    }


@router.get("/my-purchases")
def get_my_purchases(current_student: dict = Depends(get_current_student)):
    docs = list(
        orders_col.find({"buyer_student_id": current_student["student_id"]}).sort("order_date", DESCENDING)
    )
    return {"orders": [_serialize_order_for_user(o, current_student["student_id"]) for o in docs]}


@router.get("/my-sales")
def get_my_sales(current_student: dict = Depends(get_current_student)):
    docs = list(
        orders_col.find({"seller_student_id": current_student["student_id"]}).sort("order_date", DESCENDING)
    )
    return {"orders": [_serialize_order_for_user(o, current_student["student_id"]) for o in docs]}


@router.get("/token-info")
def inspect_order_token(
    token: str = Query(...),
    current_student: dict = Depends(get_current_student),
):
    token_doc = validate_approval_token(token, current_student["student_id"])
    if token_doc["entity_type"] != "order":
        raise HTTPException(status_code=400, detail="Token is not for an order.")
    order = orders_col.find_one({"order_id": token_doc["entity_id"]})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return {
        "intended_action": token_doc["intended_action"],
        "order": _serialize_order_for_user(order, current_student["student_id"]),
    }


@router.post("/respond-token")
def respond_order_via_token(
    payload: TokenDecisionRequest,
    current_student: dict = Depends(get_current_student),
):
    token_doc = validate_approval_token(payload.token, current_student["student_id"])
    if token_doc["entity_type"] != "order":
        raise HTTPException(status_code=400, detail="Invalid token entity type.")
    order = orders_col.find_one({"order_id": token_doc["entity_id"]})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    decision = payload.decision or token_doc["intended_action"]
    updated = _apply_order_decision(order, decision)
    return {
        "message": f"Order {order['order_id']} marked {updated['order_status']}.",
        "order": _serialize_order_for_user(updated, current_student["student_id"]),
    }


@router.post("/{order_id}/respond")
def respond_order_direct(
    order_id: str,
    payload: OrderDecisionRequest,
    current_student: dict = Depends(get_current_student),
):
    order = orders_col.find_one({"order_id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if order["seller_student_id"] != current_student["student_id"]:
        raise HTTPException(status_code=403, detail="Only the seller can approve or reject this order.")

    updated = _apply_order_decision(order, payload.decision)
    return {
        "message": f"Order {order_id} marked {updated['order_status']}.",
        "order": _serialize_order_for_user(updated, current_student["student_id"]),
    }


@router.post("/{order_id}/return-exchange")
def request_order_return_or_exchange(
    order_id: str,
    payload: OrderReturnExchangeRequest,
    current_student: dict = Depends(get_current_student),
):
    order = orders_col.find_one({"order_id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if order["buyer_student_id"] != current_student["student_id"]:
        raise HTTPException(status_code=403, detail="Only the buyer can request a return or exchange.")
    if order["order_status"] != "APPROVED":
        raise HTTPException(status_code=400, detail="Return or exchange can only be requested after seller approval.")

    now = utc_now()
    orders_col.update_one(
        {"order_id": order_id},
        {
            "$set": {
                "return_exchange_type": payload.action,
                "return_exchange_reason": payload.reason.strip(),
                "return_exchange_status": "REQUESTED",
                "return_exchange_date": now,
            }
        },
    )
    product = products_col.find_one({"product_id": order["product_id"]}) or {}
    send_student_email(
        receiver_student_id=order["seller_student_id"],
        sender_student_id=current_student["student_id"],
        email_type=f"ORDER_{payload.action.upper()}_REQUEST",
        subject=f"Campus Commerce — {payload.action} Request for {product.get('product_name', order_id)}",
        plain_body=(
            f"Hello,\n\n"
            f"Buyer {current_student['name']} ({current_student['student_id']}) requested a {payload.action} "
            f"for order {order_id} ({product.get('product_name', '')}).\n"
            f"Reason: {payload.reason.strip()}\n"
        ),
    )
    updated = orders_col.find_one({"order_id": order_id})
    return {
        "message": f"{payload.action} request submitted and seller notified via email.",
        "order": _serialize_order_for_user(updated, current_student["student_id"]),
    }


@router.get("/{order_id}")
def get_order_by_id(order_id: str, current_student: dict = Depends(get_current_student)):
    order = orders_col.find_one({"order_id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return {"order": _serialize_order_for_user(order, current_student["student_id"])}
