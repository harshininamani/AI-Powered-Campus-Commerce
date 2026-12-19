"""Product exchange request, secure token approval, and contact sharing endpoints."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING

from app.authentication.security import (
    create_approval_token,
    get_current_student,
    mark_token_pair_used,
    validate_approval_token,
)
from app.database.mongo import exchange_requests_col, products_col, students_col, utc_now
from app.email.mailer import (
    create_in_app_notification,
    send_exchange_request_email,
    send_student_email,
)
from app.schemas.schemas import ExchangeCreateRequest, ExchangeDecisionRequest, TokenDecisionRequest

router = APIRouter(prefix="/api/exchanges", tags=["Product Exchange"])


def _serialize_exchange(ex: dict, viewer_student_id: str) -> dict:
    doc = dict(ex)
    doc.pop("_id", None)
    is_requester = doc["requesting_student_id"] == viewer_student_id
    is_owner = doc["owner_student_id"] == viewer_student_id
    if not (is_requester or is_owner):
        raise HTTPException(status_code=403, detail="Not authorized to view this exchange.")

    req_prod = products_col.find_one({"product_id": doc["requested_product_id"]}, {"_id": 0})
    off_prod = products_col.find_one({"product_id": doc["offered_product_id"]}, {"_id": 0})
    requester = students_col.find_one(
        {"student_id": doc["requesting_student_id"]},
        {"_id": 0, "student_id": 1, "name": 1, "email": 1, "phone": 1, "department": 1},
    )
    owner = students_col.find_one(
        {"student_id": doc["owner_student_id"]},
        {"_id": 0, "student_id": 1, "name": 1, "email": 1, "phone": 1, "department": 1},
    )

    doc["requested_product"] = req_prod
    doc["offered_product"] = off_prod
    doc["requester_name"] = requester["name"] if requester else doc["requesting_student_id"]
    doc["owner_name"] = owner["name"] if owner else doc["owner_student_id"]

    if doc["exchange_status"] == "APPROVED":
        doc["authorized_contacts"] = {
            "requester": {
                "name": requester["name"],
                "student_id": requester["student_id"],
                "phone": requester["phone"],
                "email": requester["email"],
            } if requester else None,
            "owner": {
                "name": owner["name"],
                "student_id": owner["student_id"],
                "phone": owner["phone"],
                "email": owner["email"],
            } if owner else None,
        }
    else:
        doc["authorized_contacts"] = None
    return doc


def _apply_exchange_decision(ex: dict, decision: str) -> dict:
    if ex["exchange_status"] != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Exchange {ex['exchange_id']} is already {ex['exchange_status']}.",
        )
    new_status = "APPROVED" if decision == "APPROVE" else "REJECTED"
    exchange_requests_col.update_one(
        {"exchange_id": ex["exchange_id"]},
        {"$set": {"exchange_status": new_status, "responded_at": utc_now()}},
    )
    mark_token_pair_used("exchange", ex["exchange_id"])

    owner = students_col.find_one({"student_id": ex["owner_student_id"]})
    requester = students_col.find_one({"student_id": ex["requesting_student_id"]})
    req_prod = products_col.find_one({"product_id": ex["requested_product_id"]})

    if new_status == "APPROVED":
        products_col.update_many(
            {"product_id": {"$in": [ex["requested_product_id"], ex["offered_product_id"]]}},
            {"$set": {"availability_status": "EXCHANGED"}},
        )
        create_in_app_notification(
            ex["requesting_student_id"],
            "EXCHANGE_APPROVED",
            f"Exchange {ex['exchange_id']} approved by {owner['name']}! Contact details are now unlocked.",
        )
        send_student_email(
            receiver_student_id=ex["requesting_student_id"],
            sender_student_id=ex["owner_student_id"],
            email_type="EXCHANGE_APPROVAL",
            subject=f"Exchange Approved: {req_prod['product_name']} ({ex['exchange_id']})",
            plain_body=(
                f"Hello {requester['name']},\n\n"
                f"{owner['name']} approved your exchange request {ex['exchange_id']}.\n"
                f"Owner Contact: {owner['name']} | {owner['student_id']} | {owner['phone']} | {owner['email']}\n"
            ),
        )
    else:
        create_in_app_notification(
            ex["requesting_student_id"],
            "EXCHANGE_REJECTED",
            f"Exchange {ex['exchange_id']} for '{req_prod['product_name']}' was rejected.",
        )
        send_student_email(
            receiver_student_id=ex["requesting_student_id"],
            sender_student_id=ex["owner_student_id"],
            email_type="EXCHANGE_REJECTION",
            subject=f"Exchange Declined: {req_prod['product_name']} ({ex['exchange_id']})",
            plain_body=(
                f"Hello {requester['name']},\n\n"
                f"{owner['name']} declined exchange request {ex['exchange_id']}."
            ),
        )
    return exchange_requests_col.find_one({"exchange_id": ex["exchange_id"]})


@router.post("", status_code=status.HTTP_201_CREATED)
def create_exchange_request(
    payload: ExchangeCreateRequest,
    current_student: dict = Depends(get_current_student),
):
    req_prod = products_col.find_one({"product_id": payload.requested_product_id})
    off_prod = products_col.find_one({"product_id": payload.offered_product_id})
    if not req_prod or not off_prod:
        raise HTTPException(status_code=404, detail="Requested or offered product not found.")
    if req_prod["availability_status"] != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Target exchange item is unavailable.")
    if off_prod["seller_student_id"] != current_student["student_id"]:
        raise HTTPException(status_code=403, detail="You can only offer one of your own uploaded items.")
    if req_prod["seller_student_id"] == current_student["student_id"]:
        raise HTTPException(status_code=400, detail="Cannot exchange with yourself.")

    owner = students_col.find_one({"student_id": req_prod["seller_student_id"]})
    exchange_id = f"EXC-{uuid.uuid4().hex[:8].upper()}"
    doc = {
        "exchange_id": exchange_id,
        "requesting_student_id": current_student["student_id"],
        "owner_student_id": owner["student_id"],
        "requested_product_id": req_prod["product_id"],
        "offered_product_id": off_prod["product_id"],
        "message": (payload.message or "").strip(),
        "exchange_status": "PENDING",
        "created_at": utc_now(),
    }
    exchange_requests_col.insert_one(doc)

    approve_token = create_approval_token("exchange", exchange_id, owner["student_id"], "APPROVE")
    reject_token = create_approval_token("exchange", exchange_id, owner["student_id"], "REJECT")

    send_exchange_request_email(
        owner=owner,
        requester=current_student,
        requested_product=req_prod,
        offered_product=off_prod,
        exchange_id=exchange_id,
        approve_token=approve_token,
        reject_token=reject_token,
    )
    create_in_app_notification(
        owner["student_id"],
        "EXCHANGE_REQUEST",
        f"{current_student['name']} offered '{off_prod['product_name']}' in exchange for '{req_prod['product_name']}'.",
    )

    return {
        "message": f"Exchange request {exchange_id} sent to {owner['name']}!",
        "exchange": _serialize_exchange(doc, current_student["student_id"]),
        "approval_tokens": {"approve_token": approve_token, "reject_token": reject_token},
    }


@router.get("/my")
def list_my_exchanges(current_student: dict = Depends(get_current_student)):
    sid = current_student["student_id"]
    sent = list(exchange_requests_col.find({"requesting_student_id": sid}).sort("created_at", DESCENDING))
    received = list(exchange_requests_col.find({"owner_student_id": sid}).sort("created_at", DESCENDING))
    all_ex = [_serialize_exchange(x, sid) for x in sent + received]

    return {
        "all": all_ex,
        "pending": [x for x in all_ex if x["exchange_status"] == "PENDING"],
        "approved": [x for x in all_ex if x["exchange_status"] == "APPROVED"],
        "rejected": [x for x in all_ex if x["exchange_status"] == "REJECTED"],
    }


@router.get("/token-info")
def inspect_exchange_token(
    token: str = Query(...),
    current_student: dict = Depends(get_current_student),
):
    token_doc = validate_approval_token(token, current_student["student_id"])
    if token_doc["entity_type"] != "exchange":
        raise HTTPException(status_code=400, detail="Token is not for an exchange request.")
    ex = exchange_requests_col.find_one({"exchange_id": token_doc["entity_id"]})
    return {
        "intended_action": token_doc["intended_action"],
        "exchange": _serialize_exchange(ex, current_student["student_id"]),
    }


@router.post("/respond-token")
def respond_exchange_via_token(
    payload: TokenDecisionRequest,
    current_student: dict = Depends(get_current_student),
):
    token_doc = validate_approval_token(payload.token, current_student["student_id"])
    if token_doc["entity_type"] != "exchange":
        raise HTTPException(status_code=400, detail="Invalid token entity type.")
    ex = exchange_requests_col.find_one({"exchange_id": token_doc["entity_id"]})
    if not ex:
        raise HTTPException(status_code=404, detail="Exchange request not found.")
    decision = payload.decision or token_doc["intended_action"]
    updated = _apply_exchange_decision(ex, decision)
    return {
        "message": f"Exchange {ex['exchange_id']} marked {updated['exchange_status']}.",
        "exchange": _serialize_exchange(updated, current_student["student_id"]),
    }


@router.post("/{exchange_id}/respond")
def respond_exchange_direct(
    exchange_id: str,
    payload: ExchangeDecisionRequest,
    current_student: dict = Depends(get_current_student),
):
    ex = exchange_requests_col.find_one({"exchange_id": exchange_id})
    if not ex:
        raise HTTPException(status_code=404, detail="Exchange request not found.")
    if ex["owner_student_id"] != current_student["student_id"]:
        raise HTTPException(status_code=403, detail="Only the item owner can respond to this exchange.")
    updated = _apply_exchange_decision(ex, payload.decision)
    return {
        "message": f"Exchange {exchange_id} marked {updated['exchange_status']}.",
        "exchange": _serialize_exchange(updated, current_student["student_id"]),
    }
