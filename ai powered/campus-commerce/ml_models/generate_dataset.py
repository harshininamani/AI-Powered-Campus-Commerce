"""Generates a synthetic campus commerce dataset (600+ records) for price prediction."""

import os
import random
import pandas as pd

CATEGORY_CATALOG = {
    "Books": {
        "items": ["Data Structures & Algorithms", "Operating Systems Textbook", "DBMS Reference Book", "GATE CSE Prep Set", "Engineering Mathematics"],
        "brands": ["Pearson", "McGraw Hill", "Oxford", "Wiley", "MadeEasy"],
        "price_range": (350, 1400),
        "demand": "High",
    },
    "Electronics": {
        "items": ["Wireless Headphones", "Bluetooth Speaker", "USB-C Hub", "Power Bank 20000mAh", "Mechanical Keyboard"],
        "brands": ["Sony", "JBL", "Boat", "Logitech", "Anker"],
        "price_range": (900, 6500),
        "demand": "High",
    },
    "Calculators": {
        "items": ["Scientific Calculator FX-991EX", "Scientific Calculator FX-991ES", "Graphing Calculator TI-84", "Financial Calculator"],
        "brands": ["Casio", "Texas Instruments", "HP", "Sharp"],
        "price_range": (850, 7500),
        "demand": "High",
    },
    "Laptops": {
        "items": ["Student Ultrabook i5", "Coding Laptop Ryzen 5", "ThinkPad Refurbished", "MacBook Air M1"],
        "brands": ["Lenovo", "HP", "Dell", "Apple", "Asus"],
        "price_range": (32000, 88000),
        "demand": "High",
    },
    "Mobile Phones": {
        "items": ["5G Campus Smartphone", "Android Student Phone", "iPhone Pre-owned", "Budget Dual-SIM Phone"],
        "brands": ["Samsung", "OnePlus", "Xiaomi", "Apple", "Realme"],
        "price_range": (9000, 58000),
        "demand": "Medium",
    },
    "Furniture": {
        "items": ["Ergonomic Study Chair", "Foldable Study Table", "Bookshelf Rack", "Hostel Bean Bag"],
        "brands": ["Nilkamal", "IKEA", "GreenSoul", "Godrej", "Generic"],
        "price_range": (1100, 8500),
        "demand": "Medium",
    },
    "Clothing": {
        "items": ["College Varsity Hoodie", "Engineering Lab Coat", "Tech Fest Jacket", "Formal Blazer"],
        "brands": ["CampusWear", "Nike", "Puma", "Allen Solly", "Decathlon"],
        "price_range": (450, 3800),
        "demand": "Low",
    },
    "Sports Equipment": {
        "items": ["Badminton Racket Set", "Cricket Bat Willow", "Basketball Size 7", "Gym Dumbbell Pair"],
        "brands": ["Yonex", "SG", "Cosco", "Nivia", "Decathlon"],
        "price_range": (600, 4800),
        "demand": "Medium",
    },
    "Hostel Essentials": {
        "items": ["Electric Kettle 1.5L", "LED Study Desk Lamp", "Insulated Water Bottle", "Induction Cooktop", "Extension Board"],
        "brands": ["Prestige", "Philips", "Milton", "Pigeon", "Syska"],
        "price_range": (400, 3500),
        "demand": "High",
    },
}

CONDITION_MULT = {
    "New": 0.90,
    "Like New": 0.80,
    "Good": 0.68,
    "Fair": 0.54,
    "Used": 0.44,
}

USAGE_MULT = {
    "Light": 1.04,
    "Moderate": 0.96,
    "Heavy": 0.85,
}

DEMAND_MULT = {
    "High": 1.06,
    "Medium": 1.00,
    "Low": 0.92,
}


def generate_dataset(output_path=None, num_rows=600, seed=42):
    rng = random.Random(seed)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if output_path is None:
        output_path = os.path.join(base_dir, "dataset", "campus_products.csv")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    rows = []

    categories = list(CATEGORY_CATALOG.keys())
    conditions = list(CONDITION_MULT.keys())
    usages = list(USAGE_MULT.keys())

    for idx in range(1, num_rows + 1):
        cat = categories[(idx - 1) % len(categories)]
        spec = CATEGORY_CATALOG[cat]
        name = rng.choice(spec["items"])
        brand = rng.choice(spec["brands"])
        low, high = spec["price_range"]
        orig_price = round(rng.randint(low, high) / 10.0) * 10

        cond = rng.choice(conditions)
        if cond == "New":
            age_months = rng.randint(0, 3)
            usage = "Light"
        elif cond == "Like New":
            age_months = rng.randint(1, 8)
            usage = rng.choice(["Light", "Moderate"])
        elif cond == "Good":
            age_months = rng.randint(4, 18)
            usage = rng.choice(["Light", "Moderate"])
        else:
            age_months = rng.randint(10, 36)
            usage = rng.choice(usages)

        demand = rng.choices(
            [spec["demand"], "High", "Medium", "Low"], weights=[5, 2, 2, 1], k=1
        )[0]

        age_factor = max(0.38, 1.0 - (0.014 * age_months))
        market_val = (
            orig_price
            * CONDITION_MULT[cond]
            * age_factor
            * USAGE_MULT[usage]
            * DEMAND_MULT[demand]
        )
        est_market = max(50, int(round(market_val / 10.0) * 10))
        noise = rng.uniform(0.95, 1.05)
        selling_price = max(50, int(round((est_market * noise) / 10.0) * 10))

        rows.append(
            {
                "product_id": f"PRD-{idx:04d}",
                "product_name": name,
                "category": cat,
                "brand": brand,
                "original_price": orig_price,
                "product_age_months": age_months,
                "condition": cond,
                "usage_level": usage,
                "demand_level": demand,
                "estimated_market_price": est_market,
                "selling_price": selling_price,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    return output_path, len(df)


if __name__ == "__main__":
    path, count = generate_dataset()
    print(f"Generated {count} synthetic records at {path}")
