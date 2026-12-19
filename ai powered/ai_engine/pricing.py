"""AI Product Price Suggestion module.

Calculates a fair campus resale/rental price from category demand,
condition, product age, expected price, and comparable MongoDB listings.
"""

CATEGORY_DEMAND = {
    "Books": {"multiplier": 1.05, "label": "High Demand (Semester Textbooks)"},
    "Electronics": {"multiplier": 1.08, "label": "High Campus Demand"},
    "Stationery": {"multiplier": 0.95, "label": "Steady Student Demand"},
    "Furniture": {"multiplier": 0.98, "label": "Moderate Hostel/Room Demand"},
    "Clothing": {"multiplier": 0.90, "label": "Standard Demand"},
    "Others": {"multiplier": 0.96, "label": "General Campus Demand"},
}

CONDITION_FACTORS = {
    "New": 0.92,
    "Good": 0.72,
    "Used": 0.52,
}

CATEGORY_BASELINES = {
    "Books": 450,
    "Electronics": 1800,
    "Stationery": 250,
    "Furniture": 2800,
    "Clothing": 650,
    "Others": 500,
}


def suggest_product_price(
    category,
    condition,
    age_months,
    expected_price,
    transaction_type="Sell",
    products_collection=None,
):
    """Return recommended price and transparent breakdown for UI display."""
    category = category if category in CATEGORY_DEMAND else "Others"
    condition = condition if condition in CONDITION_FACTORS else "Good"

    try:
        age_months = max(0.0, float(age_months or 0))
    except (TypeError, ValueError):
        age_months = 0.0

    try:
        base_input_price = float(expected_price or 0)
    except (TypeError, ValueError):
        base_input_price = 0.0

    used_baseline = False
    if base_input_price <= 0:
        base_input_price = float(CATEGORY_BASELINES.get(category, 500))
        used_baseline = True

    condition_factor = CONDITION_FACTORS[condition]
    # Gentle monthly depreciation capped at 55% reduction
    age_factor = max(0.45, 1.0 - (0.018 * age_months))
    demand_info = CATEGORY_DEMAND[category]
    demand_multiplier = demand_info["multiplier"]

    formula_price = base_input_price * condition_factor * age_factor * demand_multiplier

    # Blend with comparable MongoDB listings in same category when available
    comparable_prices = []
    if products_collection is not None:
        cursor = products_collection.find(
            {"category": category, "status": {"$ne": "removed"}},
            {"expected_price": 1, "condition": 1},
        ).limit(20)
        for item in cursor:
            val = float(item.get("expected_price") or 0)
            if val > 0:
                comparable_prices.append(val)

    market_avg = None
    if comparable_prices:
        market_avg = sum(comparable_prices) / len(comparable_prices)
        # 70% product-specific valuation + 30% comparable campus market anchor
        suggested = (0.70 * formula_price) + (0.30 * market_avg)
    else:
        suggested = formula_price

    if transaction_type == "Rent":
        # Fair weekly campus rental rate (~12% of resale value, min ₹30)
        suggested = max(30.0, suggested * 0.12)
        unit_note = "Estimated fair weekly rental rate"
    elif transaction_type == "Exchange":
        unit_note = "Estimated fair exchange trade value"
    else:
        unit_note = "Estimated fair campus resale price"

    suggested_int = max(20, int(round(suggested / 5.0) * 5))
    min_price = max(10, int(round((suggested_int * 0.90) / 5.0) * 5))
    max_price = max(min_price + 10, int(round((suggested_int * 1.12) / 5.0) * 5))

    reasons = [
        f"Condition '{condition}' retention ({int(condition_factor * 100)}%)",
        f"Age factor for {int(age_months)} mo ({int(age_factor * 100)}%)",
        f"{demand_info['label']}",
    ]
    if market_avg is not None:
        reasons.append(f"Blended with {len(comparable_prices)} similar campus listings (avg ₹{int(round(market_avg))})")
    elif used_baseline:
        reasons.append("Estimated using category baseline price")

    return {
        "suggested_price": suggested_int,
        "min_price": min_price,
        "max_price": max_price,
        "demand_label": demand_info["label"],
        "unit_note": unit_note,
        "explanation": "; ".join(reasons) + ".",
        "comparable_count": len(comparable_prices),
    }
