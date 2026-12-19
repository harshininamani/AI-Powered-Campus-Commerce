"""AI Trust Analytics (Prototype Rule-Based Engine) & Campus Smart Assistant."""

import re


def analyze_seller_trust(seller_user, products, transactions, reviews, complaints):
    """Compute a prototype rule-based trust score and suspicious activity flags.

    NOTE: This is a deterministic prototype rule engine for demonstration.
    A production ML fraud-detection system would train supervised/unsupervised
    models (e.g., Isolation Forest / XGBoost) on historical labeled fraud events.
    """
    flags = []
    score = 88  # Base verified student score

    if not seller_user.get("is_verified"):
        score -= 20
        flags.append("College email verification not completed")

    total_listings = len(products)
    if total_listings > 12:
        score -= 10
        flags.append("Unusually high number of simultaneous active listings (>12)")

    # Check for suspiciously low pricing relative to category median
    low_price_items = [
        p for p in products if float(p.get("expected_price") or 0) <= 15 and p.get("transaction_type") == "Sell"
    ]
    if low_price_items:
        score -= 12
        flags.append(f"{len(low_price_items)} listing(s) priced suspiciously low (<= ₹15)")

    completed_orders = [t for t in transactions if t.get("status") == "Completed"]
    cancelled_orders = [t for t in transactions if t.get("status") == "Cancelled"]
    if len(completed_orders) >= 2:
        score += 6
    if len(cancelled_orders) >= 2:
        score -= 12
        flags.append(f"{len(cancelled_orders)} cancelled order(s) detected")

    ratings = [float(r.get("rating", 0)) for r in reviews if r.get("rating")]
    avg_rating = round(sum(ratings) / len(ratings), 1) if ratings else None
    if avg_rating is not None:
        if avg_rating >= 4.2:
            score += 6
        elif avg_rating < 3.0:
            score -= 15
            flags.append(f"Low average student rating ({avg_rating}/5)")

    open_complaints = [c for c in complaints if c.get("status") != "Resolved"]
    if open_complaints:
        score -= min(25, len(open_complaints) * 12)
        flags.append(f"{len(open_complaints)} active complaint(s) filed")

    score = max(10, min(100, score))
    if score >= 80:
        tier = "Trusted Campus Seller"
        badge_class = "trust-high"
    elif score >= 55:
        tier = "Moderate Trust — Verify at Pickup"
        badge_class = "trust-mid"
    else:
        tier = "High Risk — Admin Review Recommended"
        badge_class = "trust-low"

    return {
        "trust_score": score,
        "tier": tier,
        "badge_class": badge_class,
        "total_listings": total_listings,
        "completed_orders": len(completed_orders),
        "avg_rating": avg_rating or "No ratings yet",
        "review_count": len(ratings),
        "open_complaints": len(open_complaints),
        "flags": flags,
        "engine_type": "Prototype Rule-Based Heuristic Engine (non-ML)",
    }


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been",
    "it", "its", "this", "that", "these", "those", "they", "them",
    "i", "me", "my", "you", "your", "we", "can", "could", "would", "should",
    "do", "does", "did", "have", "has", "had", "will", "what", "which", "who",
    "how", "when", "where", "why", "or", "and", "of", "in", "on", "at", "to",
    "for", "with", "from", "by", "about", "any", "some", "all", "please",
    "find", "search", "show", "looking", "need", "want", "tell", "give",
    "list", "items", "item", "product", "products", "campus", "available",
    "cheap", "under", "below", "less", "than", "rs", "inr",
}

CONDITION_WORDS = {"new", "good", "used"}


def _word_tokens(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _find_matching_products(msg, products):
    """Search products using word-boundary tokens, optional condition, and price cap."""
    cap_match = re.search(r"(?:under|below|less than)\s*₹?\s*(\d+)", msg)
    price_cap = float(cap_match.group(1)) if cap_match else None

    msg_words = _word_tokens(msg)
    requested_conditions = msg_words.intersection(CONDITION_WORDS)
    content_tokens = msg_words - STOPWORDS - CONDITION_WORDS

    # Expand simple plural -> singular ("books" -> "book", "headphones" -> "headphone")
    expanded = set(content_tokens)
    for tok in content_tokens:
        if len(tok) > 3 and tok.endswith("s"):
            expanded.add(tok[:-1])

    scored = []
    for p in products:
        if p.get("status") != "available":
            continue
        price = float(p.get("expected_price") or 0)
        if price_cap is not None and price > price_cap:
            continue

        cond_lower = (p.get("condition") or "").lower()
        if requested_conditions and cond_lower not in requested_conditions:
            continue

        name_cat_words = _word_tokens(f"{p.get('name', '')} {p.get('category', '')}")
        desc_words = _word_tokens(p.get("description", ""))
        all_words = name_cat_words.union(desc_words)

        score = 0
        if expanded:
            name_hits = len(expanded.intersection(name_cat_words))
            desc_hits = len(expanded.intersection(desc_words))
            # Also allow partial prefix match inside product name/category (e.g. "headphone" -> "headphones")
            partial_hits = sum(
                1 for tok in expanded if any(tok in w for w in name_cat_words)
            )
            score = (name_hits * 5) + (desc_hits * 2) + partial_hits
            if score == 0:
                continue
        else:
            # Pure condition / price-cap query like "used" or "under 500"
            score = 1

        scored.append((score, p))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "id": str(p["_id"]),
            "name": p["name"],
            "price": int(float(p.get("expected_price") or 0)),
            "condition": p.get("condition", "Good"),
            "type": p.get("transaction_type", "Sell"),
            "category": p.get("category", "Others"),
            "age_months": p.get("age_months", 0),
            "seller_name": p.get("seller_name", "Campus Seller"),
            "description": p.get("description", ""),
        }
        for _, p in scored[:3]
    ]


def _answer_followup_question(msg, msg_words, target_products):
    """Answer direct questions ('is it used book', 'how much', 'who sells it', etc.) on target products."""
    if not target_products:
        return None

    # Check if user is asking about a specific condition (e.g., "is it used", "is it new", "what condition")
    asked_cond = msg_words.intersection(CONDITION_WORDS)
    asking_condition = bool(asked_cond) or "condition" in msg_words
    asking_price = any(w in msg_words for w in {"price", "cost", "much", "rate", "rupees"})
    asking_seller = any(w in msg_words for w in {"seller", "who", "owner"})
    asking_age = any(w in msg_words for w in {"age", "old", "months", "month"})
    asking_category = "book" in msg_words or "books" in msg_words or "category" in msg_words
    asking_details = any(w in msg_words for w in {"detail", "details", "describe", "description", "about", "info"})

    if not (asking_condition or asking_price or asking_seller or asking_age or asking_details):
        return None

    # If multiple products were in context, narrow to those matching category keyword (e.g., "book") if given
    candidates = target_products
    if "book" in msg_words or "books" in msg_words:
        book_matches = [
            p for p in target_products
            if "book" in (p.get("category", "") + " " + p.get("name", "")).lower()
        ]
        if book_matches:
            candidates = book_matches

    if len(candidates) == 1:
        p = candidates[0]
        name = p["name"]
        cond = p.get("condition", "Good")
        cat = p.get("category", "Others")
        price = int(float(p.get("expected_price") or 0))
        tx = p.get("transaction_type", "Sell")
        age = p.get("age_months", 0)
        seller = p.get("seller_name", "Campus Seller")

        if asking_condition:
            is_book = "book" in f"{cat} {name}".lower()
            if asked_cond:
                wanted = next(iter(asked_cond)).title()
                cond_match = cond.lower() == wanted.lower()
                if asking_category:
                    if cond_match and is_book:
                        return f"Yes — '{name}' is a {cond} book (Category: {cat}), listed at ₹{price} ({tx})."
                    return (
                        f"No — '{name}' is in '{cond}' condition under {cat} (not '{wanted}'), "
                        f"listed at ₹{price} ({tx})."
                    )
                if cond_match:
                    return f"Yes, '{name}' is in {cond} condition — priced at ₹{price} ({tx})."
                return f"No, '{name}' is listed in '{cond}' condition (not '{wanted}'), priced at ₹{price}."
            return f"'{name}' is in {cond} condition ({cat}, {age} month(s) old), priced at ₹{price} ({tx})."

        if asking_price:
            return f"'{name}' is listed for ₹{price} ({tx}, {cond} condition)."
        if asking_seller:
            return f"'{name}' is listed by {seller} ({p.get('seller_college_id') or 'Verified Student'})."
        if asking_age:
            return f"'{name}' is {age} month(s) old and in {cond} condition."
        if asking_details:
            return f"'{name}' ({cat}, {cond}, ₹{price}, {tx}): {p.get('description', 'No description.')}"

    # Multiple items in context (e.g., user asked "is it used book" after seeing 3 results)
    lines = []
    for p in candidates[:3]:
        cond = p.get("condition", "Good")
        price = int(float(p.get("expected_price") or 0))
        cat = p.get("category", "Others")
        lines.append(f"• {p['name']} — Condition: {cond}, Category: {cat}, Price: ₹{price} ({p.get('transaction_type', 'Sell')})")
    prefix = "Here are the exact condition & category details from those listings:"
    return {"reply": prefix + "\n" + "\n".join(lines), "context_ids": [str(p["_id"]) for p in candidates[:3]]}


def generate_assistant_reply(user_message, products=None, context_products=None):
    """Answer student questions, handle follow-up references ('it'/'this'), and search live products."""
    msg = (user_message or "").strip().lower()
    if not msg:
        return {
            "reply": "Ask me about buying, selling, exchanging, renting, AI pricing, or searching for campus items!",
            "matched_products": [],
            "context_ids": [],
        }

    msg_words = _word_tokens(msg)
    products = products or []
    context_products = context_products or []

    # 1. Greetings
    if msg_words.issubset({"hi", "hello", "hey", "hii", "hola", "namaste", "thanks", "thank", "you", "ok", "okay"}):
        if "thanks" in msg_words or "thank" in msg_words:
            return {"reply": "You're welcome! Let me know if you need help finding any campus item.", "matched_products": [], "context_ids": []}
        return {
            "reply": "Hi! Ask me to find campus items (e.g. 'find used books under 300') or ask about any listing's price, condition, or seller.",
            "matched_products": [],
            "context_ids": [],
        }

    # 2. Check if user named a specific product in their message (even without "find")
    explicit_ref = any(w in msg_words for w in {"it", "this", "that", "one"})
    if explicit_ref and context_products:
        followup = _answer_followup_question(msg, msg_words, context_products)
        if followup:
            if isinstance(followup, dict):
                return {
                    "reply": followup["reply"],
                    "matched_products": [],
                    "context_ids": followup["context_ids"],
                }
            return {
                "reply": followup,
                "matched_products": [],
                "context_ids": [str(p["_id"]) for p in context_products],
            }

    # Check if user asked a question about a named product (e.g. "is python used book?", "price of office chair")
    is_yes_no_or_info = msg.startswith(("is ", "are ", "what ", "how much", "who ", "tell "))
    if is_yes_no_or_info:
        generic_cat_words = {"book", "books", "electronics", "stationery", "furniture", "clothing", "others"}
        specific_tokens = msg_words - STOPWORDS - CONDITION_WORDS - generic_cat_words
        lookup_tokens = specific_tokens or (msg_words - STOPWORDS - CONDITION_WORDS)
        named_matches = [
            p for p in products
            if p.get("status") == "available"
            and any(tok in _word_tokens(p.get("name", "")) for tok in lookup_tokens)
        ]
        if named_matches:
            followup = _answer_followup_question(msg, msg_words, named_matches[:3])
            if followup:
                if isinstance(followup, dict):
                    return {"reply": followup["reply"], "matched_products": [], "context_ids": followup["context_ids"]}
                return {"reply": followup, "matched_products": [], "context_ids": [str(p["_id"]) for p in named_matches[:3]]}

    # 3. Follow-up question without "it" when user only has context and asks "price?" / "condition?" / "used?"
    if context_products and msg_words.intersection({"condition", "price", "cost", "seller", "old", "age", "used", "new", "good"}) and not any(
        w in msg_words for w in {"find", "search", "show", "looking", "want", "need", "list", "all"}
    ):
        followup = _answer_followup_question(msg, msg_words, context_products)
        if followup:
            if isinstance(followup, dict):
                return {"reply": followup["reply"], "matched_products": [], "context_ids": followup["context_ids"]}
            return {"reply": followup, "matched_products": [], "context_ids": [str(p["_id"]) for p in context_products]}

    # 4. Product search intent
    search_triggers = {
        "find", "search", "show", "looking", "need", "want", "cheap", "under", "below",
        "book", "books", "headphone", "headphones", "chair", "stationery", "electronics",
        "bottle", "calculator", "hoodie", "furniture", "clothing", "python", "used", "new",
    }
    if products and msg_words.intersection(search_triggers):
        matched = _find_matching_products(msg, products)
        if matched:
            lines = [f"I found {len(matched)} matching listing(s) on campus:"]
            for item in matched:
                lines.append(f"• {item['name']} — ₹{item['price']} ({item['condition']}, {item['type']})")
            lines.append("Ask me e.g. 'is it used?' or 'who is the seller?' to check details.")
            return {
                "reply": "\n".join(lines),
                "matched_products": matched,
                "context_ids": [item["id"] for item in matched],
            }
        if msg_words.intersection({"find", "search", "show", "looking", "need", "want"}):
            return {
                "reply": "I couldn't find an active campus listing matching that exact request. Try browsing all categories on the Browse page!",
                "matched_products": [],
                "context_ids": [],
            }

    # 5. Platform workflow Q&A
    if "rent" in msg_words or "renting" in msg_words:
        return {
            "reply": "To rent an item: open any 'Rent' listing in Browse Products, select your rental duration (1 Week, 2 Weeks, or 1 Month), and confirm Campus Pickup.",
            "matched_products": [],
            "context_ids": [],
        }
    if "exchange" in msg_words or "exchanging" in msg_words:
        return {
            "reply": "To exchange an item: open a listing, choose 'Exchange', describe the campus item you are offering in return, and coordinate pickup once the seller confirms!",
            "matched_products": [],
            "context_ids": [],
        }
    if any(w in msg_words for w in {"sell", "upload", "price", "pricing"}):
        return {
            "reply": "Go to the 'Sell' page, upload your product photo, select Category, Condition, Age, and Expected Price. The AI Suggested Price card calculates a fair value using depreciation and campus demand.",
            "matched_products": [],
            "context_ids": [],
        }
    if any(w in msg_words for w in {"track", "order", "orders", "pickup"}):
        return {
            "reply": "Open 'Track Order' in the top menu to view the 4-stage timeline: Order Placed → Seller Confirmed → Ready for Pickup → Completed.",
            "matched_products": [],
            "context_ids": [],
        }
    if any(w in msg_words for w in {"safe", "scam", "trust", "fraud", "report"}):
        return {
            "reply": "Always check the seller's college email badge and AI Trust Score on the product details page, inspect items in person on campus, and report suspicious listings if needed.",
            "matched_products": [],
            "context_ids": [],
        }

    return {
        "reply": (
            "I didn't quite catch that! You can ask me:\n"
            "• 'Find used books under 300'\n"
            "• 'Is python a used book?' (or 'is it used?' after a search)\n"
            "• 'How does renting or exchanging work?'\n"
            "• 'How do I track my order?'"
        ),
        "matched_products": [],
        "context_ids": [],
    }
