"""Loads the saved RandomForestRegressor model to predict second-hand campus resale prices."""

import json
import os
import joblib
import pandas as pd

from ml_models.train_model import METRICS_PATH, MODEL_PATH, train_price_model

_MODEL = None
_METRICS = None

# Condition-based second-hand resale baseline percentages of Original Price
CONDITION_BASELINES = {
    "Like New": (0.70, 0.85, "70–85%"),
    "New": (0.75, 0.88, "75–88%"),
    "Very Good": (0.55, 0.70, "55–70%"),
    "Good": (0.40, 0.55, "40–55%"),
    "Fair": (0.32, 0.45, "32–45%"),
    "Used": (0.25, 0.40, "25–40%"),
}

MODEL_CONDITION_MAP = {
    "Very Good": "Like New",
    "Used": "Fair",
}


def _ensure_model_loaded():
    global _MODEL, _METRICS
    if _MODEL is None:
        if not os.path.exists(MODEL_PATH):
            train_price_model()
        _MODEL = joblib.load(MODEL_PATH)
    if _METRICS is None and os.path.exists(METRICS_PATH):
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            _METRICS = json.load(f)
    return _MODEL, _METRICS or {}


def predict_resale_price(
    category: str,
    condition: str,
    original_price: float,
    product_age_months: int = 6,
    usage_level: str = "Moderate",
    demand_level: str = "High",
    brand: str = "Generic",
    expected_price: float | None = None,
):
    model, metrics = _ensure_model_loaded()

    orig = max(50.0, float(original_price or 500))
    age = max(0, int(product_age_months or 0))
    cond_clean = condition or "Good"
    model_cond = MODEL_CONDITION_MAP.get(cond_clean, cond_clean)

    # Map extended 7 categories cleanly onto trained model categories
    cat_model_map = {
        "Clothing & Fashion": "Clothing",
        "Stationery & Study Supplies": "Stationery",
        "Electronics & Gadgets": "Electronics",
        "Books & Educational Materials": "Books",
        "Sports & Fitness": "Sports Equipment",
        "Bags & Accessories": "Hostel Essentials",
    }
    model_cat = cat_model_map.get(category or "Electronics", category or "Electronics")

    row = pd.DataFrame(
        [
            {
                "category": model_cat,
                "brand": brand or "Generic",
                "condition": model_cond,
                "usage_level": usage_level or "Moderate",
                "demand_level": demand_level or "High",
                "original_price": orig,
                "product_age_months": age,
            }
        ]
    )

    ml_raw = float(model.predict(row)[0])

    low_pct, high_pct, pct_label = CONDITION_BASELINES.get(cond_clean, (0.40, 0.55, "40–55%"))
    demand_adj = 0.03 if demand_level == "High" else (-0.03 if demand_level == "Low" else 0.0)
    age_adj = -min(0.06, age * 0.003)
    target_ratio = max(low_pct, min(high_pct, ((low_pct + high_pct) / 2.0) + demand_adj + age_adj))
    condition_mid = orig * target_ratio

    # Blend ML estimate smoothly with the condition-based resale band
    blended = (0.55 * condition_mid) + (0.45 * max(orig * low_pct * 0.9, min(orig * high_pct * 1.05, ml_raw)))
    predicted = max(20.0, min(orig * 0.90, blended))
    predicted_int = int(round(predicted / 5.0) * 5)
    min_price = max(20, int(round((orig * low_pct) / 5.0) * 5))
    max_price = max(min_price + 10, int(round((orig * high_pct) / 5.0) * 5))

    exp_val = float(expected_price) if expected_price not in (None, "", 0) else None
    compare_target = exp_val if exp_val is not None else float(predicted_int)
    savings_vs_orig = max(0, int(round(orig - compare_target)))
    discount_pct = max(0, int(round((savings_vs_orig / max(1.0, orig)) * 100)))

    explanation = (
        f"Estimated resale price uses the {cond_clean} condition baseline ({pct_label} of ₹{int(round(orig))} MRP), "
        f"calibrated for {category}, {age} months age, and {demand_level} campus demand. "
        f"Disclaimer: This AI estimate is a guide for second-hand pricing and not a certified market appraisal."
    )

    if exp_val is not None:
        diff_pct = ((exp_val - predicted_int) / max(1.0, predicted_int)) * 100
        if diff_pct > 15:
            comparison = f"Seller price is {round(diff_pct)}% above AI estimated value"
            buyer_verdict = f"Negotiate closer to ₹{predicted_int} (still saves ₹{savings_vs_orig} vs MRP)"
            recommendation = (
                f"Consider setting your asking price near ₹{predicted_int} "
                f"(condition band ₹{min_price}–₹{max_price}) for faster campus buyer interest."
            )
        elif diff_pct < -15:
            comparison = f"Seller price is {abs(round(diff_pct))}% below AI estimated value (Great Deal)"
            buyer_verdict = f"Great Buy! Save ₹{savings_vs_orig} ({discount_pct}% OFF Original Price)"
            recommendation = (
                f"Competitively priced — buyers save ₹{savings_vs_orig} ({discount_pct}% OFF original ₹{int(round(orig))})."
            )
        else:
            comparison = "Fairly priced — aligns with second-hand AI estimate"
            buyer_verdict = f"Worth Buying! Save ₹{savings_vs_orig} ({discount_pct}% OFF Original Price)"
            recommendation = (
                f"Asking price sits cleanly inside the ₹{min_price}–₹{max_price} ({pct_label}) band for {cond_clean} {category}."
            )
    else:
        comparison = f"Second-hand AI estimate ({pct_label} of Original Price)"
        buyer_verdict = f"Expected buyer savings: ₹{savings_vs_orig} ({discount_pct}% OFF Original Price)"
        recommendation = (
            f"Suggested second-hand range: ₹{min_price}–₹{max_price} ({pct_label} of ₹{int(round(orig))} original price)."
        )

    return {
        "original_price": int(round(orig)),
        "student_expected_price": int(round(exp_val)) if exp_val is not None else None,
        "ai_predicted_price": predicted_int,
        "condition_baseline_pct": pct_label,
        "savings_vs_original": savings_vs_orig,
        "discount_pct": discount_pct,
        "buyer_verdict": buyer_verdict,
        "estimated_price_range": {"min": min_price, "max": max_price},
        "price_comparison": comparison,
        "recommendation": recommendation,
        "explanation": explanation,
        "model_metrics": {
            "model_type": metrics.get("model_type", "RandomForestRegressor"),
            "mae": metrics.get("mae"),
            "r2_score": metrics.get("r2_score"),
        },
    }
