"""Module 3, 4 & 5: Product Listing, Smart Search, Search History, and Personalized AI Recommendations."""

import os
import re
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo import ASCENDING, DESCENDING

from app.ai.insights import (
    _category_query_filter,
    build_personalized_recommendations,
    detect_product_from_image,
    enrich_prediction_with_real_data,
    generate_product_insight,
    run_price_prediction,
)
from app.authentication.security import decode_access_token, get_current_student
from app.config import settings
from app.database.mongo import orders_col, products_col, search_history_col, students_col, utc_now
from app.email.mailer import create_in_app_notification, send_student_email
from app.schemas.schemas import PricePredictRequest, ProductDescriptionRequest, ProductUpdateRequest
from app.services.image_utils import resolve_image_extension

router = APIRouter(prefix="/api", tags=["Module 3 & 5: Products, Search & AI"])
optional_bearer = HTTPBearer(auto_error=False)

CATEGORY_DEFAULTS = {
    "Clothing & Fashion": "/assets/clothing-sample.jpg",
    "Clothing": "/assets/clothing-sample.jpg",
    "Stationery & Study Supplies": "/assets/stationery-sample.jpg",
    "Stationery": "/assets/stationery-sample.jpg",
    "Electronics & Gadgets": "/assets/laptop-sample.jpg",
    "Electronics": "/assets/headphones-sample.jpg",
    "Books & Educational Materials": "/assets/book-sample.jpg",
    "Books": "/assets/book-sample.jpg",
    "Hostel Essentials": "/assets/kettle-sample.jpg",
    "Sports & Fitness": "/assets/sports-sample.jpg",
    "Sports Equipment": "/assets/sports-sample.jpg",
    "Bags & Accessories": "/assets/bag-sample.svg",
    "Calculators": "/assets/calculator-sample.jpg",
    "Laptops": "/assets/laptop-sample.jpg",
    "Mobile Phones": "/assets/phone-sample.jpg",
    "Furniture": "/assets/chair-sample.jpg",
    "Others": "/assets/bag-sample.svg",
}


def _enrich_product_public(product: dict) -> dict:
    item = dict(product)
    item.pop("_id", None)
    seller = students_col.find_one(
        {"student_id": item["seller_student_id"]},
        {"_id": 0, "name": 1, "department": 1, "year": 1, "role": 1, "is_verified": 1},
    )
    item["seller_name"] = seller["name"] if seller else item["seller_student_id"]
    item["seller_department"] = seller.get("department", "") if seller else ""
    item["seller_year"] = seller.get("year", "") if seller else ""
    item["seller_role"] = seller.get("role", "student") if seller else "student"
    item["seller_verified"] = bool(seller.get("is_verified", True)) if seller else False
    return item


@router.post("/ai/predict-price")
async def ai_predict_price(
    payload: PricePredictRequest,
    current_student: dict = Depends(get_current_student),
):
    payload_dict = payload.model_dump()
    base = run_price_prediction(payload_dict)
    return await enrich_prediction_with_real_data(base, payload_dict, products_col, orders_col)


@router.post("/ai/predict-from-image")
async def ai_predict_from_image(
    image: UploadFile = File(...),
    hint: str = Form(default=""),
    current_student: dict = Depends(get_current_student),
):
    content = await image.read()
    resolve_image_extension(image.filename, image.content_type, content)
    detected = detect_product_from_image(image.filename or "", content, hint, products_col)
    base = run_price_prediction(detected)
    enriched = await enrich_prediction_with_real_data(base, detected, products_col, orders_col)
    enriched["detected"] = detected
    return enriched


@router.post("/ai/describe")
async def ai_describe_product(
    payload: ProductDescriptionRequest,
    current_student: dict = Depends(get_current_student),
):
    return await generate_product_insight(
        payload.product_name, payload.category, payload.condition, payload.usage_level
    )


@router.get("/ai/recommendations")
def ai_personalized_recommendations(
    limit: int = Query(default=4, ge=1, le=12),
    current_student: dict = Depends(get_current_student),
):
    sid = current_student["student_id"]
    all_products = list(products_col.find({"is_removed": {"$ne": True}}))
    logs = list(search_history_col.find({"student_id": sid}).sort("created_at", DESCENDING).limit(15))
    past_orders = list(orders_col.find({"buyer_student_id": sid}).sort("order_date", DESCENDING).limit(10))
    recs = build_personalized_recommendations(all_products, current_student, logs, past_orders, limit=limit)
    return {
        "recommendations": [_enrich_product_public(p) for p in recs],
        "recent_searches": [l["query"] for l in logs if l.get("query")][:6],
    }


@router.get("/products")
def list_products(
    q: str = Query(default=""),
    category: str = Query(default="All"),
    listing_type: str = Query(default="All"),
    condition: str = Query(default="All"),
    min_price: float | None = Query(default=None),
    max_price: float | None = Query(default=None),
    sort: str = Query(default="latest"),
    only_available: bool = Query(default=False),
    exclude_self: bool = Query(default=False),
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_bearer),
):
    filt: dict = {"is_removed": {"$ne": True}}
    viewer_id = None
    if credentials and credentials.credentials:
        try:
            payload = decode_access_token(credentials.credentials)
            viewer_id = payload.get("sub")
        except Exception:
            viewer_id = None

    if exclude_self and viewer_id:
        filt["seller_student_id"] = {"$ne": viewer_id}
    if category and category != "All":
        filt["category"] = _category_query_filter(category)
    if listing_type and listing_type != "All":
        filt["listing_type"] = listing_type
    if condition and condition != "All":
        filt["condition"] = condition

    price_cond: dict = {}
    if min_price is not None and min_price >= 0:
        price_cond["$gte"] = min_price
    if max_price is not None and max_price > 0:
        price_cond["$lte"] = max_price
    if price_cond:
        filt["expected_price"] = price_cond

    if only_available:
        filt["availability_status"] = "AVAILABLE"
    if q.strip():
        escaped = re.escape(q.strip())
        filt["$or"] = [
            {"product_name": {"$regex": escaped, "$options": "i"}},
            {"description": {"$regex": escaped, "$options": "i"}},
            {"category": {"$regex": escaped, "$options": "i"}},
            {"brand": {"$regex": escaped, "$options": "i"}},
        ]

    # Record search history for Module 5 personalized recommendations when logged in
    if viewer_id and (q.strip() or (category and category != "All")):
        try:
            search_history_col.insert_one(
                {
                    "student_id": viewer_id,
                    "query": q.strip(),
                    "category": category,
                    "listing_type": listing_type,
                    "created_at": utc_now(),
                }
            )
        except Exception:
            pass

    sort_spec = [("created_at", DESCENDING)]
    if sort == "price_asc":
        sort_spec = [("expected_price", ASCENDING), ("created_at", DESCENDING)]
    elif sort == "price_desc":
        sort_spec = [("expected_price", DESCENDING), ("created_at", DESCENDING)]
    elif sort == "discount":
        sort_spec = [("discount_pct", DESCENDING), ("created_at", DESCENDING)]
    elif sort == "popular":
        sort_spec = [("popularity_score", DESCENDING), ("created_at", DESCENDING)]

    docs = list(products_col.find(filt).sort(sort_spec))
    return {"products": [_enrich_product_public(p) for p in docs]}


@router.get("/products/my")
def my_uploaded_products(current_student: dict = Depends(get_current_student)):
    docs = list(
        products_col.find(
            {"seller_student_id": current_student["student_id"], "is_removed": {"$ne": True}}
        ).sort("created_at", DESCENDING)
    )
    return {"products": [_enrich_product_public(p) for p in docs]}


@router.get("/products/{product_id}")
def get_product_detail(product_id: str):
    product = products_col.find_one({"product_id": product_id, "is_removed": {"$ne": True}})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    return {"product": _enrich_product_public(product)}


@router.post("/products/upload", status_code=status.HTTP_201_CREATED)
async def upload_product(
    product_name: str = Form(...),
    category: str = Form(...),
    condition: str = Form(...),
    original_price: float = Form(...),
    expected_price: float = Form(...),
    product_age_months: int = Form(default=6),
    usage_level: str = Form(default="Moderate"),
    demand_level: str = Form(default="High"),
    brand: str = Form(default="Generic"),
    listing_type: str = Form(default="Sell"),
    rental_period_unit: str = Form(default="Week"),
    description: str = Form(default=""),
    image: UploadFile | None = File(default=None),
    images: list[UploadFile] = File(default=[]),
    current_student: dict = Depends(get_current_student),
):
    if listing_type not in ("Sell", "Exchange", "Rent"):
        raise HTTPException(status_code=400, detail="listing_type must be 'Sell', 'Exchange', or 'Rent'.")

    prediction = run_price_prediction(
        {
            "category": category,
            "condition": condition,
            "original_price": original_price,
            "product_age_months": product_age_months,
            "usage_level": usage_level,
            "demand_level": demand_level,
            "brand": brand,
            "expected_price": expected_price,
        }
    )

    uploaded_urls: list[str] = []
    all_files = []
    if image and image.filename:
        all_files.append(image)
    for f in images:
        if f and f.filename:
            all_files.append(f)

    for up in all_files[:5]:
        content = await up.read()
        if not content:
            continue
        ext = resolve_image_extension(up.filename, up.content_type, content)
        filename = f"{uuid.uuid4().hex[:10]}{ext}"
        save_path = os.path.join(settings.UPLOAD_DIR, filename)
        with open(save_path, "wb") as f:
            f.write(content)
        uploaded_urls.append(f"/uploads/{filename}")

    default_img = CATEGORY_DEFAULTS.get(category, "/assets/bag-sample.svg")
    product_images = uploaded_urls if uploaded_urls else [default_img]
    image_url = product_images[0]

    orig_val = max(1.0, float(original_price))
    exp_val = max(1.0, float(expected_price))
    discount_pct = max(0, round(((orig_val - exp_val) / orig_val) * 100))

    product_id = f"PRD-{uuid.uuid4().hex[:6].upper()}"
    doc = {
        "product_id": product_id,
        "seller_student_id": current_student["student_id"],
        "product_name": product_name.strip(),
        "description": description.strip() or f"{product_name.strip()} in {condition} condition.",
        "category": category,
        "brand": brand.strip() or "Generic",
        "condition": condition,
        "usage_level": usage_level,
        "product_age_months": int(product_age_months),
        "original_price": orig_val,
        "expected_price": exp_val,
        "ai_predicted_price": float(prediction["ai_predicted_price"]),
        "discount_pct": discount_pct,
        "product_image": image_url,
        "product_images": product_images,
        "availability_status": "AVAILABLE",
        "listing_type": listing_type,
        "rental_period_unit": rental_period_unit if listing_type == "Rent" else None,
        "popularity_score": 75,
        "is_reported": False,
        "report_reason": "",
        "is_removed": False,
        "created_at": utc_now(),
    }
    products_col.insert_one(doc)

    # Smart Product Matching notification
    interested_students = list(
        students_col.find(
            {
                "student_id": {"$ne": current_student["student_id"]},
                "interests": category,
            }
        ).limit(5)
    )
    for match_stu in interested_students:
        create_in_app_notification(
            match_stu["student_id"],
            "PRODUCT_MATCH",
            f"New {category} match: '{doc['product_name']}' listed at ₹{int(doc['expected_price'])} ({listing_type}).",
        )
        send_student_email(
            receiver_student_id=match_stu["student_id"],
            sender_student_id=current_student["student_id"],
            email_type="PRODUCT_MATCHING",
            subject=f"Campus Match Found: {doc['product_name']} ({category})",
            plain_body=(
                f"Hello {match_stu['name']},\n\n"
                f"A new item matching your {category} interests was just listed on Campus Commerce:\n"
                f"Product: {doc['product_name']} ({listing_type})\n"
                f"Condition: {doc['condition']}\n"
                f"Price: ₹{int(doc['expected_price'])}\n"
            ),
        )

    return {
        "message": "Product listed successfully!",
        "product": _enrich_product_public(doc),
        "ai_prediction": prediction,
    }


@router.put("/products/{product_id}")
def update_my_product(
    product_id: str,
    payload: ProductUpdateRequest,
    current_student: dict = Depends(get_current_student),
):
    product = products_col.find_one({"product_id": product_id, "is_removed": {"$ne": True}})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    if product["seller_student_id"] != current_student["student_id"]:
        raise HTTPException(status_code=403, detail="Only the seller can edit this listing.")

    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    orig_val = float(updates.get("original_price", product.get("original_price") or 1))
    exp_val = float(updates.get("expected_price", product.get("expected_price") or 1))
    updates["discount_pct"] = max(0, round(((orig_val - exp_val) / max(1.0, orig_val)) * 100))

    if any(k in updates for k in ("category", "condition", "original_price", "expected_price", "product_age_months")):
        pred = run_price_prediction(
            {
                "category": updates.get("category", product["category"]),
                "condition": updates.get("condition", product["condition"]),
                "original_price": orig_val,
                "product_age_months": updates.get("product_age_months", product.get("product_age_months", 6)),
                "expected_price": exp_val,
            }
        )
        updates["ai_predicted_price"] = float(pred["ai_predicted_price"])

    products_col.update_one({"product_id": product_id}, {"$set": updates})
    updated = products_col.find_one({"product_id": product_id})
    return {"message": f"Listing '{updated['product_name']}' updated.", "product": _enrich_product_public(updated)}


@router.delete("/products/{product_id}")
def delete_my_product(product_id: str, current_student: dict = Depends(get_current_student)):
    product = products_col.find_one({"product_id": product_id, "is_removed": {"$ne": True}})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    if product["seller_student_id"] != current_student["student_id"]:
        raise HTTPException(status_code=403, detail="Only the seller can remove this listing.")
    products_col.update_one(
        {"product_id": product_id},
        {"$set": {"is_removed": True, "availability_status": "REMOVED"}},
    )
    return {"message": f"Listing '{product['product_name']}' removed."}
