"""Seeds initial campus catalog, demo student, orders, reviews, and complaints when DB is empty."""

from werkzeug.security import generate_password_hash
from db import (
    complaints_col,
    products_col,
    reviews_col,
    transactions_col,
    users_col,
    utc_now,
)


def seed_initial_data_if_empty():
    if products_col.count_documents({}) > 0:
        return

    now = utc_now()

    # Demo students so orders, sellers, and reviews have real MongoDB IDs
    demo_student = users_col.find_one({"email": "student@campus.edu"})
    if not demo_student:
        res = users_col.insert_one(
            {
                "full_name": "Harshini Reddy",
                "email": "student@campus.edu",
                "college_id": "22CSE104",
                "password_hash": generate_password_hash("Student@123"),
                "role": "student",
                "is_verified": True,
                "verification_code": "VERIFIED",
                "is_active": True,
                "interests": ["Books", "Electronics"],
                "created_at": now,
            }
        )
        demo_student = users_col.find_one({"_id": res.inserted_id})

    seller_user = users_col.find_one({"email": "arjun@campus.edu"})
    if not seller_user:
        res = users_col.insert_one(
            {
                "full_name": "Arjun Mehta",
                "email": "arjun@campus.edu",
                "college_id": "21CSE042",
                "password_hash": generate_password_hash("Seller@123"),
                "role": "student",
                "is_verified": True,
                "verification_code": "VERIFIED",
                "is_active": True,
                "interests": ["Electronics", "Furniture"],
                "created_at": now,
            }
        )
        seller_user = users_col.find_one({"_id": res.inserted_id})

    sample_products = [
        {
            "name": "Data Structures Book",
            "description": "Complete Data Structures & Algorithms textbook bundle for B.Tech CSE 2nd year. Clean pages, minimal pencil notes.",
            "category": "Books",
            "condition": "Used",
            "age_months": 10,
            "expected_price": 250,
            "ai_suggested_price": 260,
            "transaction_type": "Sell",
            "image_url": "/static/images/book-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 24,
            "created_at": now,
        },
        {
            "name": "Wireless Headphones",
            "description": "Matte black Bluetooth over-ear headphones with 30-hour battery life and USB-C charging cable. Ideal for hostel study sessions.",
            "category": "Electronics",
            "condition": "Good",
            "age_months": 6,
            "expected_price": 1299,
            "ai_suggested_price": 1250,
            "transaction_type": "Sell",
            "image_url": "/static/images/headphones-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 41,
            "created_at": now,
        },
        {
            "name": "Water Bottle",
            "description": "Brand new insulated stainless steel sky-blue flask (750ml). Keeps water cold all day during classes.",
            "category": "Others",
            "condition": "New",
            "age_months": 1,
            "expected_price": 299,
            "ai_suggested_price": 320,
            "transaction_type": "Sell",
            "image_url": "/static/images/bottle-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 18,
            "created_at": now,
        },
        {
            "name": "Office Chair",
            "description": "Ergonomic black mesh study chair with lumbar support and smooth wheels. Pick up from Block C Hostel.",
            "category": "Furniture",
            "condition": "Used",
            "age_months": 14,
            "expected_price": 2499,
            "ai_suggested_price": 2400,
            "transaction_type": "Rent",
            "image_url": "/static/images/chair-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 32,
            "created_at": now,
        },
        {
            "name": "Scientific Calculator FX-991EX",
            "description": "Casio FX-991EX Classwiz engineering calculator in great working condition. Available for semester exchange or purchase.",
            "category": "Stationery",
            "condition": "Good",
            "age_months": 8,
            "expected_price": 650,
            "ai_suggested_price": 620,
            "transaction_type": "Exchange",
            "image_url": "/static/images/calculator-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 15,
            "created_at": now,
        },
        {
            "name": "Campus Tech Fest Hoodie (Size M)",
            "description": "Navy blue official college hoodie, worn twice, washed and clean.",
            "category": "Clothing",
            "condition": "Good",
            "age_months": 4,
            "expected_price": 450,
            "ai_suggested_price": 440,
            "transaction_type": "Sell",
            "image_url": "/static/images/clothing-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 11,
            "created_at": now,
        },
        {
            "name": "Engineering Lab Coat (White, Size L)",
            "description": "Crisp white cotton B.Tech chemistry & workshop lab coat, freshly laundered and ready for semester labs.",
            "category": "Clothing",
            "condition": "New",
            "age_months": 1,
            "expected_price": 320,
            "ai_suggested_price": 300,
            "transaction_type": "Sell",
            "image_url": "/static/images/labcoat-sample.jpg",
            "seller_id": str(seller_user["_id"]),
            "seller_name": seller_user["full_name"],
            "seller_email": seller_user["email"],
            "seller_college_id": seller_user["college_id"],
            "status": "available",
            "is_reported": False,
            "report_reason": "",
            "views": 9,
            "created_at": now,
        },
    ]
    inserted = products_col.insert_many(sample_products)
    first_product_id = str(inserted.inserted_ids[0])

    # Seed sample transaction for Track Order
    if transactions_col.count_documents({}) == 0:
        transactions_col.insert_one(
            {
                "order_code": "ORD-2026-1001",
                "product_id": first_product_id,
                "product_name": "Data Structures Book",
                "product_image": "/static/images/book-sample.jpg",
                "category": "Books",
                "transaction_type": "Buy",
                "rental_duration": "N/A",
                "exchange_offer": "N/A",
                "amount": 250,
                "payment_method": "Campus Pickup Cash",
                "buyer_id": str(demo_student["_id"]),
                "buyer_name": demo_student["full_name"],
                "buyer_email": demo_student["email"],
                "seller_id": str(seller_user["_id"]),
                "seller_name": seller_user["full_name"],
                "seller_email": seller_user["email"],
                "status": "Seller Confirmed",
                "status_history": [
                    {"status": "Order Placed", "timestamp": now, "note": "Placed by student."},
                    {"status": "Seller Confirmed", "timestamp": now, "note": "Seller confirmed meetup at Central Library."},
                ],
                "created_at": now,
                "updated_at": now,
            }
        )

    # Seed reviews matching reference screen
    if reviews_col.count_documents({}) == 0:
        reviews_col.insert_many(
            [
                {
                    "product_id": first_product_id,
                    "product_name": "Data Structures Book",
                    "seller_id": str(seller_user["_id"]),
                    "seller_name": seller_user["full_name"],
                    "reviewer_id": str(demo_student["_id"]),
                    "reviewer_name": "Harshini",
                    "rating": 5,
                    "comment": "Great platform! Very helpful for campus students.",
                    "created_at": now,
                },
                {
                    "product_id": first_product_id,
                    "product_name": "Wireless Headphones",
                    "seller_id": str(seller_user["_id"]),
                    "seller_name": seller_user["full_name"],
                    "reviewer_id": str(demo_student["_id"]),
                    "reviewer_name": "Karthik V.",
                    "rating": 5,
                    "comment": "AI suggested price helped me buy headphones at a fair student price.",
                    "created_at": now,
                },
                {
                    "product_id": first_product_id,
                    "product_name": "Office Chair",
                    "seller_id": str(seller_user["_id"]),
                    "seller_name": seller_user["full_name"],
                    "reviewer_id": str(demo_student["_id"]),
                    "reviewer_name": "Sneha P.",
                    "rating": 4,
                    "comment": "Smooth campus pickup and clear order tracking steps!",
                    "created_at": now,
                },
            ]
        )

    # Seed sample complaints for Admin Dashboard
    if complaints_col.count_documents({}) == 0:
        complaints_col.insert_many(
            [
                {
                    "reporter_id": str(demo_student["_id"]),
                    "reporter_name": demo_student["full_name"],
                    "target_type": "order",
                    "target_id": "ORD-2026-0998",
                    "subject": "Product not delivered",
                    "description": "Seller postponed hostel pickup twice.",
                    "status": "Open",
                    "admin_note": "",
                    "created_at": now,
                },
                {
                    "reporter_id": str(demo_student["_id"]),
                    "reporter_name": "Rohan K.",
                    "target_type": "product",
                    "target_id": first_product_id,
                    "subject": "Fake listing",
                    "description": "Suspicious duplicate image uploaded.",
                    "status": "Under Review",
                    "admin_note": "Checking seller verification.",
                    "created_at": now,
                },
            ]
        )
