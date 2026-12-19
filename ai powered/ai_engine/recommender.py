"""AI Smart Search and Personalized Recommendations module."""

import re

SYNONYM_MAP = {
    "book": ["books", "textbook", "notes", "guide", "novel", "data structures"],
    "headphone": ["headphones", "earphone", "earphones", "headset", "audio"],
    "laptop": ["electronics", "macbook", "notebook", "charger"],
    "chair": ["furniture", "desk", "table", "stool"],
    "pen": ["stationery", "notebook", "calculator", "pencil"],
    "shirt": ["clothing", "hoodie", "jacket", "tshirt"],
}


def _tokenize(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _expand_tokens(tokens):
    expanded = set(tokens)
    for tok in list(tokens):
        for key, synonyms in SYNONYM_MAP.items():
            if tok == key or tok in synonyms:
                expanded.add(key)
                expanded.update(synonyms)
    return expanded


def smart_search_products(products, query="", category="All", condition="All", user_profile=None, search_logs=None):
    """Score and rank products by keyword relevance, filters, and student interests."""
    query = (query or "").strip()
    query_tokens = _expand_tokens(_tokenize(query))

    # Build user preference profile from interests + recent search history
    preferred_categories = set()
    history_tokens = set()
    if user_profile:
        preferred_categories.update(user_profile.get("interests") or [])
    if search_logs:
        for log in search_logs:
            cat = log.get("category")
            if cat and cat != "All":
                preferred_categories.add(cat)
            history_tokens.update(_tokenize(log.get("query", "")))

    scored = []
    for product in products:
        if product.get("status") == "removed":
            continue
        if category and category != "All" and product.get("category") != category:
            continue
        if condition and condition != "All" and product.get("condition") != condition:
            continue

        name = product.get("name", "")
        desc = product.get("description", "")
        cat = product.get("category", "")
        cond = product.get("condition", "")
        tx_type = product.get("transaction_type", "")

        haystack_tokens = _tokenize(f"{name} {desc} {cat} {cond} {tx_type}")

        score = 0.0
        if query:
            name_lower = name.lower()
            q_lower = query.lower()
            if q_lower in name_lower:
                score += 12.0
            elif q_lower in desc.lower():
                score += 6.0

            overlap = query_tokens.intersection(haystack_tokens)
            score += len(overlap) * 3.5

            if score == 0:
                continue  # Skip completely unrelated items during active keyword search

        # Personalization boost
        if cat in preferred_categories:
            score += 2.5
        if history_tokens:
            score += len(history_tokens.intersection(haystack_tokens)) * 1.0

        # Freshness / popularity slight tiebreaker
        score += min(2.0, float(product.get("views", 0)) * 0.05)

        item = dict(product)
        item["_relevance_score"] = round(score, 2)
        scored.append(item)

    scored.sort(key=lambda p: (p["_relevance_score"], p.get("created_at", "")), reverse=True)
    return scored


def get_personalized_recommendations(products, user_profile=None, search_logs=None, limit=4):
    """Return personalized product suggestions with explanation badges."""
    preferred_categories = []
    if user_profile:
        preferred_categories.extend(user_profile.get("interests") or [])

    history_queries = []
    if search_logs:
        for log in search_logs:
            if log.get("category") and log["category"] != "All":
                preferred_categories.append(log["category"])
            if log.get("query"):
                history_queries.append(log["query"])

    cat_counts = {}
    for c in preferred_categories:
        cat_counts[c] = cat_counts.get(c, 0) + 1

    history_tokens = _expand_tokens(_tokenize(" ".join(history_queries)))

    ranked = []
    for product in products:
        if product.get("status") != "available":
            continue

        score = 1.0
        reason = "Popular on campus"
        cat = product.get("category", "")
        tokens = _tokenize(f"{product.get('name', '')} {product.get('description', '')}")

        if cat in cat_counts:
            score += 4.0 + cat_counts[cat]
            reason = f"Matches your interest in {cat}"

        overlap = history_tokens.intersection(tokens)
        if overlap:
            score += len(overlap) * 3.0
            reason = "Based on your recent searches"

        item = dict(product)
        item["recommend_reason"] = reason
        item["_rec_score"] = score
        ranked.append(item)

    ranked.sort(key=lambda p: p["_rec_score"], reverse=True)
    return ranked[:limit]
