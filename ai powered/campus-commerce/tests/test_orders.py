def test_full_buy_and_secure_seller_approval_workflow(api_client):
    # Step 1: Rahul (KITS101) logs in and uploads a calculator
    rahul_token = api_client.post(
        "/api/auth/login", json={"student_id": "KITS101", "password": "Rahul@123"}
    ).json()["access_token"]

    up = api_client.post(
        "/api/products/upload",
        headers={"Authorization": f"Bearer {rahul_token}"},
        data={
            "product_name": "Casio Scientific Calculator",
            "category": "Calculators",
            "condition": "Like New",
            "original_price": "1400",
            "expected_price": "800",
            "product_age_months": "4",
            "listing_type": "Sell",
        },
    )
    assert up.status_code == 201
    product_id = up.json()["product"]["product_id"]

    # Step 2: Priya (KITS102) logs in and orders Rahul's calculator
    priya_token = api_client.post(
        "/api/auth/login", json={"student_id": "KITS102", "password": "Priya@123"}
    ).json()["access_token"]

    order_res = api_client.post(
        "/api/orders",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"product_id": product_id},
    )
    assert order_res.status_code == 201
    order_data = order_res.json()
    order_id = order_data["order"]["order_id"]
    approve_token = order_data["approval_tokens"]["approve_token"]

    # Privacy check: before approval, Priya must NOT see Rahul's phone
    assert order_data["order"]["order_status"] == "PENDING"
    assert order_data["order"]["seller_contact"] is None

    # Security check: Priya cannot approve her own purchase using Rahul's token
    hijack = api_client.post(
        "/api/orders/respond-token",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"token": approve_token, "decision": "APPROVE"},
    )
    assert hijack.status_code == 403

    # Rahul approves using the single-use token
    approve_res = api_client.post(
        "/api/orders/respond-token",
        headers={"Authorization": f"Bearer {rahul_token}"},
        json={"token": approve_token, "decision": "APPROVE"},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["order"]["order_status"] == "APPROVED"

    # Single-use check: reusing token fails
    reuse = api_client.post(
        "/api/orders/respond-token",
        headers={"Authorization": f"Bearer {rahul_token}"},
        json={"token": approve_token, "decision": "APPROVE"},
    )
    assert reuse.status_code == 400

    # Priya now sees Rahul's contact details on her approved order
    priya_orders = api_client.get(
        "/api/orders/my-purchases", headers={"Authorization": f"Bearer {priya_token}"}
    ).json()["orders"]
    matched = next(o for o in priya_orders if o["order_id"] == order_id)
    assert matched["order_status"] == "APPROVED"
    assert matched["seller_contact"]["student_id"] == "KITS101"
    assert matched["seller_contact"]["email"] == "rahul.kits101@campus.edu"
    assert matched["seller_contact"]["phone"]
    assert isinstance(matched.get("seller_products"), list)
