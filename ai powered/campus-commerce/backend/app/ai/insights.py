"""Module 5 & 6 AI helpers: Price prediction, personalized product recommendations, Trust Analytics, and Smart Assistant."""

import os
import re
import httpx
from app.config import settings
from ml_models.price_prediction import predict_resale_price


CATEGORY_ALIASES = {
    "Clothing": ["Clothing", "Clothing & Fashion"],
    "Clothing & Fashion": ["Clothing & Fashion", "Clothing"],
    "Stationery": ["Stationery", "Stationery & Study Supplies", "Calculators"],
    "Stationery & Study Supplies": ["Stationery & Study Supplies", "Stationery", "Calculators"],
    "Electronics": ["Electronics", "Electronics & Gadgets", "Laptops", "Mobile Phones", "Calculators"],
    "Electronics & Gadgets": ["Electronics & Gadgets", "Electronics", "Laptops", "Mobile Phones", "Calculators"],
    "Books": ["Books", "Books & Educational Materials"],
    "Books & Educational Materials": ["Books & Educational Materials", "Books"],
    "Hostel Essentials": ["Hostel Essentials", "Furniture"],
    "Sports": ["Sports", "Sports Equipment", "Sports & Fitness"],
    "Sports Equipment": ["Sports Equipment", "Sports & Fitness", "Sports"],
    "Sports & Fitness": ["Sports & Fitness", "Sports Equipment", "Sports"],
    "Bags": ["Bags", "Bags & Accessories", "Others"],
    "Bags & Accessories": ["Bags & Accessories", "Bags", "Others"],
}


def _category_query_filter(category: str):
    if category in CATEGORY_ALIASES:
        return {"$in": CATEGORY_ALIASES[category]}
    return category


async def enrich_prediction_with_real_data(
    base_result: dict,
    payload: dict,
    products_col,
    orders_col,
) -> dict:
    """Connect ML price prediction to live MongoDB campus comparables & external market/AI APIs."""
    category = payload.get("category", "Electronics")
    product_name = (payload.get("product_name") or "").strip()
    brand = (payload.get("brand") or "").strip()
    orig = max(50.0, float(payload.get("original_price") or 500))

    # 1. Query real MongoDB campus marketplace listings in same category
    cat_filter = {"category": _category_query_filter(category), "is_removed": {"$ne": True}}
    candidates = list(products_col.find(cat_filter, {"_id": 0}).limit(35))
    sold_orders = orders_col.count_documents(
        {"category": _category_query_filter(category), "order_status": "APPROVED"}
    )

    # Rank & filter comparables relevant to product_name/brand and realistic MRP price band
    search_tokens = _tokens(f"{product_name} {brand}") - {"generic", "item", "product"}
    low_band = orig * 0.20
    high_band = orig * 3.0
    scored = []
    for doc in candidates:
        exp = float(doc.get("expected_price") or 0)
        if exp <= 0:
            continue
        title_tokens = _tokens(f"{doc.get('product_name', '')} {doc.get('brand', '')}")
        overlap = len(search_tokens & title_tokens) if search_tokens else 0
        cond_match = 1 if doc.get("condition") == payload.get("condition") else 0
        in_price_band = low_band <= exp <= high_band
        # Exclude wildly mismatched price tiers (e.g. ₹32,500 laptops when estimating a ₹1,500 calculator)
        if overlap == 0 and not in_price_band:
            continue
        scored.append((overlap * 5 + (2 if in_price_band else 0) + cond_match, doc))
    scored.sort(key=lambda x: x[0], reverse=True)

    comparables = [
        {
            "product_id": d["product_id"],
            "product_name": d["product_name"],
            "condition": d.get("condition", "Good"),
            "expected_price": round(float(d.get("expected_price") or 0)),
            "original_price": round(float(d.get("original_price") or 0)),
            "availability_status": d.get("availability_status", "AVAILABLE"),
        }
        for _, d in scored[:4]
    ]

    live_prices = [c["expected_price"] for c in comparables]
    live_avg = round(sum(live_prices) / len(live_prices)) if live_prices else None
    live_min = min(live_prices) if live_prices else None
    live_max = max(live_prices) if live_prices else None

    # Blend Random Forest ML estimate with relevant MongoDB comparables when >= 1 relevant record exists
    ml_price = float(base_result["ai_predicted_price"])
    blended_price = ml_price
    if live_avg is not None and low_band <= live_avg <= orig * 1.15:
        weight_live = 0.35 if len(live_prices) >= 2 else 0.25
        blended_price = (1.0 - weight_live) * ml_price + weight_live * live_avg
        blended_price = max(30.0, min(orig * 0.96, blended_price))

    final_price = int(round(blended_price / 5.0) * 5)
    min_price = max(20, int(round((final_price * 0.90) / 5.0) * 5))
    max_price = max(min_price + 10, int(round((final_price * 1.10) / 5.0) * 5))

    # 2. Live External Market / AI API Connections
    external_matches = []
    retail_api_status = "UNAVAILABLE_FALLBACK"
    llm_api_status = "NOT_CONFIGURED"
    llm_insight = None

    query_term = product_name or (brand if brand and brand.lower() != "generic" else category)
    if query_term and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(
                    "https://dummyjson.com/products/search",
                    params={"q": query_term, "limit": 3},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get("products", [])[:3]:
                        usd_price = float(item.get("price") or 0)
                        if usd_price > 0:
                            external_matches.append(
                                {
                                    "title": item.get("title"),
                                    "category": item.get("category"),
                                    "retail_inr_ref": round(usd_price * 84),
                                    "rating": item.get("rating"),
                                }
                            )
                    retail_api_status = "CONNECTED_DUMMYJSON"
        except Exception:
            retail_api_status = "OFFLINE_FALLBACK"

        if settings.EXTERNAL_AI_API_KEY and settings.EXTERNAL_AI_API_URL:
            try:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    ai_resp = await client.post(
                        settings.EXTERNAL_AI_API_URL,
                        headers={"Authorization": f"Bearer {settings.EXTERNAL_AI_API_KEY}"},
                        json={
                            "prompt": (
                                f"Give a 1-sentence campus resale market note for {query_term} ({category}, "
                                f"{payload.get('condition')} condition, MRP ₹{round(orig)}, predicted ₹{final_price})."
                            )
                        },
                    )
                    if ai_resp.status_code == 200:
                        llm_insight = ai_resp.json().get("text") or ai_resp.json().get("description")
                        llm_api_status = "CONNECTED_EXTERNAL_AI"
                    else:
                        llm_api_status = f"HTTP_{ai_resp.status_code}"
            except Exception:
                llm_api_status = "TIMEOUT_FALLBACK"

    updated = dict(base_result)
    updated["ml_raw_predicted_price"] = int(round(ml_price))
    updated["ai_predicted_price"] = final_price
    updated["estimated_price_range"] = {"min": min_price, "max": max_price}
    if llm_insight:
        updated["recommendation"] = llm_insight
    elif live_avg is not None:
        updated["recommendation"] = (
            f"{base_result['recommendation']} Calibrated against {len(candidates)} live campus listing(s) "
            f"(live avg ₹{live_avg})."
        )

    updated["real_data_insights"] = {
        "total_category_listings": len(candidates),
        "completed_category_orders": sold_orders,
        "comparable_count": len(comparables),
        "live_campus_avg": live_avg,
        "live_campus_min": live_min,
        "live_campus_max": live_max,
        "comparables": comparables,
        "external_retail_matches": external_matches,
        "api_connections": {
            "mongodb_campus_data": "CONNECTED_LIVE",
            "ml_random_forest_api": "CONNECTED_MODEL",
            "external_retail_api": retail_api_status,
            "external_ai_api": llm_api_status,
        },
    }
    return updated


IMAGE_CATALOG_RULES = [
    ({"calculator", "casio", "fx991", "fx", "scientific"}, "Scientific Calculator", "Stationery & Study Supplies", "Casio", 900, "Very Good", 4),
    ({"laptop", "macbook", "ultrabook", "thinkpad", "dell", "hp", "lenovo", "asus"}, "Student Coding Laptop", "Electronics & Gadgets", "HP", 45000, "Very Good", 12),
    ({"iphone", "phone", "smartphone", "mobile", "tablet", "ipad", "samsung", "powerbank"}, "Study Tablet / Gadget", "Electronics & Gadgets", "Samsung", 15000, "Like New", 5),
    ({"headphone", "headphones", "earphone", "earbuds", "speaker", "bluetooth", "boat", "sony", "jbl"}, "Bluetooth Headphones / Speaker", "Electronics & Gadgets", "boAt", 1500, "Good", 6),
    ({"keyboard", "mouse", "webcam", "monitor"}, "Keyboard / Wireless Mouse", "Electronics & Gadgets", "Logitech", 800, "Good", 6),
    ({"book", "textbook", "novel", "python", "java", "algorithm", "gate", "notes", "aptitude", "reference"}, "College Textbook", "Books & Educational Materials", "Pearson", 800, "Good", 6),
    ({"chair", "stool", "mattress", "storage", "laundry", "basket", "fan"}, "Hostel Essential Item", "Hostel Essentials", "Usha", 1800, "Very Good", 6),
    ({"lamp", "light", "led", "drafter", "geometry", "clipboard", "pen", "stationery", "drawing"}, "Study Supply / Lamp", "Stationery & Study Supplies", "Philips", 700, "Very Good", 4),
    ({"kettle", "heater", "iron", "flask", "bottle"}, "Electric Kettle / Hostel Item", "Hostel Essentials", "Prestige", 1000, "Good", 6),
    ({"hoodie", "jacket", "shirt", "tshirt", "jeans", "kurta", "traditional", "shoes", "sneakers"}, "Second-Hand Campus Apparel", "Clothing & Fashion", "CampusWear", 1500, "Good", 5),
    ({"badminton", "racket", "cricket", "bat", "football", "basketball", "tennis", "yoga", "mat"}, "Sports & Fitness Gear", "Sports & Fitness", "Yonex", 1000, "Good", 5),
    ({"bag", "backpack", "handbag", "watch", "wristwatch", "wallet", "sunglasses"}, "College Bag / Accessory", "Bags & Accessories", "Wildcraft", 1200, "Good", 6),
]


def detect_product_from_image(filename: str, content_bytes: bytes, hint: str, products_col) -> dict:
    """Infer product name, category, brand, condition, and estimated MRP from an uploaded image & optional hint."""
    clean_text = f"{hint or ''} {os.path.splitext(filename or '')[0]}".replace("_", " ").replace("-", " ")
    tokens = _tokens(clean_text)

    for kw_set, prod_name, cat, brand, mrp, cond, age in IMAGE_CATALOG_RULES:
        if tokens & kw_set:
            return {
                "product_name": hint.strip() if hint.strip() else prod_name,
                "category": cat,
                "brand": brand,
                "original_price": mrp,
                "condition": cond,
                "product_age_months": age,
                "usage_level": "Light" if cond in ("New", "Like New") else "Moderate",
                "demand_level": "High",
                "detection_source": "Image Filename / Keyword Classifier",
                "matched_confident": True,
            }

    # Check live MongoDB product catalog for keyword match
    if tokens:
        for doc in products_col.find({"is_removed": {"$ne": True}}, {"_id": 0}).limit(50):
            p_tokens = _tokens(f"{doc.get('product_name', '')} {doc.get('category', '')}")
            if tokens & p_tokens:
                return {
                    "product_name": doc["product_name"],
                    "category": doc.get("category", "Others"),
                    "brand": doc.get("brand", "Generic"),
                    "original_price": max(150, round(float(doc.get("original_price") or doc.get("expected_price") or 1000))),
                    "condition": doc.get("condition", "Good"),
                    "product_age_months": int(doc.get("product_age_months") or 6),
                    "usage_level": doc.get("usage_level", "Moderate"),
                    "demand_level": "High",
                    "detection_source": "Matched Live MongoDB Campus Catalog",
                    "matched_confident": True,
                }

    # Generic filename fallback (e.g. IMG_2026.jpg): derive deterministic visual profile from image size/bytes
    size_kb = max(1, len(content_bytes) // 1024)
    fallback_mrp = 900 if size_kb < 80 else (1500 if size_kb < 300 else 2200)
    return {
        "product_name": hint.strip() if hint.strip() else "Uploaded Campus Item",
        "category": "Electronics & Gadgets" if size_kb >= 120 else "Books & Educational Materials",
        "brand": "Generic",
        "original_price": fallback_mrp,
        "condition": "Good",
        "product_age_months": 6,
        "usage_level": "Moderate",
        "demand_level": "High",
        "detection_source": "Uploaded Image Auto-Profile (pick an item tag if you want to refine)",
        "matched_confident": False,
    }


def run_price_prediction(payload: dict) -> dict:
    return predict_resale_price(
        category=payload.get("category", "Electronics"),
        condition=payload.get("condition", "Good"),
        original_price=payload.get("original_price", 500),
        product_age_months=payload.get("product_age_months", 6),
        usage_level=payload.get("usage_level", "Moderate"),
        demand_level=payload.get("demand_level", "High"),
        brand=payload.get("brand", "Generic"),
        expected_price=payload.get("expected_price"),
    )


async def generate_product_insight(product_name: str, category: str, condition: str, usage_level: str) -> dict:
    if settings.EXTERNAL_AI_API_KEY and settings.EXTERNAL_AI_API_URL:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    settings.EXTERNAL_AI_API_URL,
                    headers={"Authorization": f"Bearer {settings.EXTERNAL_AI_API_KEY}"},
                    json={
                        "prompt": (
                            f"Write a concise 2-sentence college marketplace listing description for "
                            f"{product_name} ({category}, {condition} condition, {usage_level} usage)."
                        )
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = data.get("text") or data.get("description")
                    if text:
                        return {"source": "external_ai_api", "description": text}
        except Exception:
            pass

    return {
        "source": "local_campus_template",
        "description": (
            f"{product_name} ({category}) in {condition} condition with {usage_level.lower()} campus usage. "
            f"Ideal for students and staff looking for reliable campus pickup."
        ),
    }


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def build_personalized_recommendations(
    products: list[dict],
    user: dict,
    search_logs: list[dict],
    past_orders: list[dict],
    limit: int = 6,
) -> list[dict]:
    """Rank available items using user interests, search history, and past activity."""
    sid = user.get("student_id")
    interest_set = set(user.get("interests") or [])

    search_categories = {}
    search_words = set()
    for log in search_logs:
        cat = log.get("category")
        if cat and cat != "All":
            search_categories[cat] = search_categories.get(cat, 0) + 1
        search_words.update(_tokens(log.get("query", "")))

    past_categories = set()
    for o in past_orders:
        if o.get("category"):
            past_categories.add(o["category"])

    ranked = []
    for p in products:
        if p.get("availability_status") != "AVAILABLE" or p.get("is_removed"):
            continue
        if p.get("seller_student_id") == sid:
            continue

        score = 1.0
        reasons = []
        cat = p.get("category", "")
        text_tokens = _tokens(f"{p.get('product_name', '')} {p.get('description', '')} {cat}")

        if cat in interest_set:
            score += 5.0
            reasons.append(f"Matches your {cat} interest")
        if cat in search_categories:
            score += 3.5 + min(3.0, search_categories[cat])
            reasons.append(f"Frequent {cat} searches")
        if search_words and search_words.intersection(text_tokens):
            score += 3.0 * len(search_words.intersection(text_tokens))
            reasons.append("Matches your recent search history")
        if cat in past_categories:
            score += 2.5
            reasons.append("Similar to your previous campus orders")

        item = dict(p)
        item.pop("_id", None)
        item["recommend_score"] = round(score, 2)
        item["recommend_reason"] = reasons[0] if reasons else "Trending on campus"
        ranked.append(item)

    ranked.sort(key=lambda x: x["recommend_score"], reverse=True)
    return ranked[:limit]


def analyze_user_trust(
    user: dict,
    listings: list[dict],
    orders_as_seller: list[dict],
    orders_as_buyer: list[dict],
    reviews: list[dict],
    complaints: list[dict],
) -> dict:
    """Prototype rule-based trust analytics with transparent per-factor explanation."""
    score = 86
    flags = []
    breakdown = [
        {"factor": "Baseline Verified Campus Score", "delta": "+86", "reason": "Starting trust baseline for campus accounts"}
    ]

    if not user.get("is_verified"):
        score -= 18
        flags.append("College ID / official email verification pending")
        breakdown.append({"factor": "Unverified ID / Email", "delta": "-18", "reason": "College ID & official email verification pending"})
    else:
        breakdown.append({"factor": "College ID & Email Verified", "delta": "+0", "reason": "Official campus verification complete"})

    if not user.get("is_active", True):
        score -= 35
        flags.append("Account currently suspended")
        breakdown.append({"factor": "Suspended Account", "delta": "-35", "reason": "Account deactivated by admin"})

    if len(listings) > 12:
        score -= 10
        flags.append("High volume of listings (>12)")
        breakdown.append({"factor": "High Listing Volume", "delta": "-10", "reason": f"{len(listings)} active listings exceeds normal threshold (12)"})

    very_cheap = [
        p for p in listings
        if p.get("listing_type") == "Sell" and float(p.get("expected_price") or 0) <= 15
    ]
    if very_cheap:
        score -= 12
        flags.append(f"{len(very_cheap)} unusually low-priced Sell listing(s) (<= ₹15)")
        breakdown.append({"factor": "Price Anomaly Check", "delta": "-12", "reason": f"{len(very_cheap)} Sell item(s) listed at <= ₹15"})

    approved_seller = sum(1 for o in orders_as_seller if o.get("order_status") == "APPROVED")
    rejected_seller = sum(1 for o in orders_as_seller if o.get("order_status") == "REJECTED")
    if approved_seller >= 1:
        bonus = min(8, approved_seller * 3)
        score += bonus
        breakdown.append({"factor": "Completed Seller Approvals", "delta": f"+{bonus}", "reason": f"{approved_seller} approved campus sale(s)"})
    if rejected_seller >= 3:
        score -= 10
        flags.append(f"{rejected_seller} rejected order requests")
        breakdown.append({"factor": "Frequent Order Rejections", "delta": "-10", "reason": f"{rejected_seller} rejected buyer requests"})

    ratings = [float(r.get("rating", 0)) for r in reviews if r.get("rating")]
    avg_rating = round(sum(ratings) / len(ratings), 1) if ratings else None
    if avg_rating is not None:
        if avg_rating >= 4.2:
            score += 6
            breakdown.append({"factor": "High Peer Ratings", "delta": "+6", "reason": f"Average rating {avg_rating}/5 across {len(ratings)} review(s)"})
        elif avg_rating < 3.0:
            score -= 15
            flags.append(f"Low average review rating ({avg_rating}/5)")
            breakdown.append({"factor": "Low Peer Ratings", "delta": "-15", "reason": f"Average rating {avg_rating}/5 is below 3.0"})

    open_complaints = [c for c in complaints if c.get("status") not in ("Resolved", "Dismissed")]
    if open_complaints:
        penalty = min(25, len(open_complaints) * 12)
        score -= penalty
        flags.append(f"{len(open_complaints)} active complaint(s)")
        breakdown.append({"factor": "Open Admin Complaints", "delta": f"-{penalty}", "reason": f"{len(open_complaints)} unresolved report(s)"})

    score = max(10, min(100, score))
    if score >= 80:
        tier = "Trusted Campus Member"
        badge = "badge-ok"
    elif score >= 55:
        tier = "Moderate Trust — Verify at Meetup"
        badge = "badge-warn"
    else:
        tier = "Suspicious Activity — Admin Review"
        badge = "badge-err"

    if flags:
        explanation = f"Score {score}/100 ({tier}): adjusted due to {', '.join(flags)}."
    else:
        explanation = (
            f"Score {score}/100 ({tier}): verified member with zero complaints, zero price anomalies, "
            f"{len(listings)} listing(s), and {approved_seller} completed sale(s)."
        )

    return {
        "student_id": user["student_id"],
        "name": user["name"],
        "role": user.get("role", "student"),
        "is_verified": bool(user.get("is_verified", False)),
        "trust_score": score,
        "tier": tier,
        "badge_class": badge,
        "listings_count": len(listings),
        "completed_sales": approved_seller,
        "purchases_count": len(orders_as_buyer),
        "avg_rating": avg_rating if avg_rating is not None else "No ratings yet",
        "review_count": len(ratings),
        "open_complaints": len(open_complaints),
        "flags": flags,
        "score_breakdown": breakdown,
        "explanation": explanation,
        "engine_note": "Prototype Rule-Based Trust Engine (deterministic heuristics; non-ML)",
    }


def answer_campus_assistant(message: str, products: list[dict]) -> dict:
    msg = (message or "").strip().lower()
    words = _tokens(msg)
    if not msg:
        return {"reply": "Ask me to find products or explain Buying, Selling, Exchanging, and Renting!", "matched_products": []}

    if words.issubset({"hi", "hello", "hey", "namaste", "thanks", "thank", "you"}):
        return {
            "reply": "Hi! Ask me to search campus items (e.g., 'find calculator under 1000' or 'python book') or ask how Buy, Sell, Exchange, Rent, or AI Pricing works.",
            "matched_products": [],
        }

    # 1. Explicit workflow Q&A (when user asks "how", "when", "what", etc. without searching a specific item)
    is_question_about_rules = any(w in words for w in {"how", "when", "why", "explain", "work", "works", "policy", "safe", "scam", "trust", "fraud", "complaint", "report", "review", "rating"})
    if is_question_about_rules or words.intersection({"renting", "exchanging", "selling", "buying", "pricing"}):
        if "rent" in words or "renting" in words or "rental" in words:
            return {
                "reply": "To rent an item: filter by 'Rent' in Buy & Search Products (or upload your own with Listing Type = Rent), select your rental period (e.g. 1 Week, 2 Weeks, 1 Month), and confirm the request. Seller contact unlocks after approval!",
                "matched_products": [],
            }
        if "exchange" in words or "exchanging" in words:
            return {
                "reply": "To exchange items: open Buy / Sell / Exchange / Rent -> Exchange Products, select an item listed for Exchange, choose one of your own uploaded items to offer, and send the request. Once approved, both contacts are shared!",
                "matched_products": [],
            }
        if any(w in words for w in {"sell", "selling", "upload", "price", "pricing", "ai"}):
            return {
                "reply": "To sell or list an item: open Sell / Rent / List Item, enter product details & image, click 'Predict AI Price' to get a Random Forest estimate based on category, condition, age & demand, then submit!",
                "matched_products": [],
            }
        if any(w in words for w in {"buy", "buying", "order", "contact", "phone", "number", "shared"}):
            return {
                "reply": "To buy: open any item and click 'Buy Now'. The seller receives an email with secure single-use Approve/Reject links. Seller phone & email are shared only after seller approval.",
                "matched_products": [],
            }
        if any(w in words for w in {"complaint", "report", "review", "rating", "safe", "scam", "trust", "fraud"}):
            return {
                "reply": "You can check every seller's AI Trust Score here, submit 1-5 star reviews or file complaints on Reviews, Ratings & Complaints, or report suspicious listings from a product page for Admin review.",
                "matched_products": [],
            }

    # 2. Product search (works for full phrases like "i want python book" OR single keywords like "python")
    cap_match = re.search(r"(?:under|below|less than)\s*₹?\s*(\d+)", msg)
    price_cap = float(cap_match.group(1)) if cap_match else None
    stopwords = {
        "i", "me", "my", "we", "you", "a", "an", "the", "is", "are", "do", "does",
        "find", "search", "show", "looking", "need", "want", "give", "get", "have",
        "for", "under", "below", "less", "than", "please", "any", "some", "campus",
        "can", "in", "on", "of", "to", "with", "it", "this", "that", "buy", "rent",
    }
    query_words = {re.sub(r"s$", "", w) if len(w) > 3 else w for w in (words - stopwords)}
    category_aliases = {
        "book": "Books", "textbook": "Books", "note": "Books",
        "electronic": "Electronics", "headphone": "Electronics", "earphone": "Electronics",
        "calculator": "Calculators", "stationery": "Stationery",
        "laptop": "Laptops", "phone": "Mobile Phones", "mobile": "Mobile Phones",
        "furniture": "Furniture", "chair": "Furniture",
        "clothing": "Clothing", "hoodie": "Clothing", "shirt": "Clothing",
        "sport": "Sports Equipment", "hostel": "Hostel Essentials", "bottle": "Hostel Essentials",
    }

    exact_matches = []
    unavailable_matches = []
    category_fallback = []
    requested_cats = {category_aliases[w] for w in query_words if w in category_aliases}
    specific_words = query_words - set(category_aliases.keys())

    for p in products:
        if p.get("is_removed"):
            continue
        price = float(p.get("expected_price") or 0)
        if price_cap is not None and price > price_cap:
            continue

        is_avail = p.get("availability_status") == "AVAILABLE"
        name_brand_cat = _tokens(f"{p.get('product_name', '')} {p.get('brand', '')} {p.get('category', '')}")
        name_brand_norm = {re.sub(r"s$", "", w) if len(w) > 3 else w for w in name_brand_cat}
        desc_norm = {re.sub(r"s$", "", w) if len(w) > 3 else w for w in _tokens(p.get("description", ""))}

        if specific_words:
            specific_hits = sum(
                1 for sw in specific_words
                if sw in name_brand_norm or sw in desc_norm or any(sw in w for w in name_brand_norm)
            )
            if specific_hits > 0:
                score = (specific_hits * 10) + (3 if p.get("category") in requested_cats else 0)
                if is_avail:
                    exact_matches.append((score, p))
                else:
                    unavailable_matches.append((score, p))
            elif is_avail and p.get("category") in requested_cats:
                category_fallback.append((1, p))
        elif requested_cats:
            if p.get("category") in requested_cats or any(qw in name_brand_norm for qw in query_words):
                if is_avail:
                    exact_matches.append((5, p))
                else:
                    unavailable_matches.append((5, p))
        elif price_cap is not None and is_avail:
            exact_matches.append((1, p))

    def _fmt(item):
        return {
            "product_id": item["product_id"],
            "product_name": item["product_name"],
            "expected_price": int(float(item.get("expected_price") or 0)),
            "condition": item.get("condition", "Good"),
            "listing_type": item.get("listing_type", "Sell"),
            "availability_status": item.get("availability_status", "AVAILABLE"),
        }

    if exact_matches:
        exact_matches.sort(key=lambda pair: pair[0], reverse=True)
        top = [_fmt(p) for _, p in exact_matches[:3]]
        lines = [f"I found {len(top)} available campus listing(s):"]
        for m in top:
            lines.append(f"• {m['product_name']} — ₹{m['expected_price']} ({m['condition']}, {m['listing_type']})")
        return {"reply": "\n".join(lines), "matched_products": top}

    if unavailable_matches:
        unavailable_matches.sort(key=lambda pair: pair[0], reverse=True)
        top = [_fmt(p) for _, p in unavailable_matches[:3]]
        lines = ["I found matching listing(s), though they are currently pending/unavailable:"]
        for m in top:
            lines.append(
                f"• {m['product_name']} — ₹{m['expected_price']} ({m['condition']}, {m['listing_type']} — {m['availability_status']})"
            )
        return {"reply": "\n".join(lines), "matched_products": top}

    if category_fallback:
        top = [_fmt(p) for _, p in category_fallback[:3]]
        missing_terms = ", ".join(sorted(specific_words))
        lines = [f"No exact '{missing_terms}' listing is available right now, but here are available items in that category:"]
        for m in top:
            lines.append(f"• {m['product_name']} — ₹{m['expected_price']} ({m['condition']}, {m['listing_type']})")
        return {"reply": "\n".join(lines), "matched_products": top}

    if query_words or price_cap is not None:
        term = " ".join(sorted(words - stopwords)) or msg
        return {
            "reply": f"No active campus listing found for '{term}' right now. You can add its category to your Profile Interests to get an automatic email when someone lists it!",
            "matched_products": [],
        }

    return {
        "reply": (
            "I'm your Campus AI Assistant! Try asking:\n"
            "• 'Find headphones under 2000'\n"
            "• 'How do I rent or exchange items?'\n"
            "• 'How does AI price prediction work?'\n"
            "• 'When is seller phone number shared?'"
        ),
        "matched_products": [],
    }
