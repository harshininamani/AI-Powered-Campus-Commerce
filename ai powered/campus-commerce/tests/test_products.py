def test_product_upload_and_search(api_client):
    login = api_client.post("/api/auth/login", json={"student_id": "KITS101", "password": "Rahul@123"})
    token = login.json()["access_token"]

    upload = api_client.post(
        "/api/products/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "product_name": "Scientific Calculator FX-991EX",
            "category": "Calculators",
            "condition": "Good",
            "original_price": "1500",
            "expected_price": "850",
            "product_age_months": "6",
            "usage_level": "Moderate",
            "listing_type": "Sell",
            "description": "Casio engineering calculator",
        },
    )
    assert upload.status_code == 201
    prod = upload.json()["product"]
    assert prod["seller_student_id"] == "KITS101"
    assert prod["ai_predicted_price"] > 0

    search = api_client.get("/api/products?q=Scientific+Calculator")
    assert search.status_code == 200
    names = [p["product_name"] for p in search.json()["products"]]
    assert "Scientific Calculator FX-991EX" in names

    # Seller's own items are hidden from Browse when exclude_self=true
    own_hidden = api_client.get(
        "/api/products?exclude_self=true&only_available=true",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert own_hidden.status_code == 200
    assert all(p["seller_student_id"] != "KITS101" for p in own_hidden.json()["products"])

    # Second-hand min/max price filter & lowest-price sort
    under500 = api_client.get("/api/products?min_price=50&max_price=500&sort=price_asc")
    assert under500.status_code == 200
    u_prices = [p["expected_price"] for p in under500.json()["products"]]
    assert len(u_prices) >= 10
    assert all(50 <= p <= 500 for p in u_prices)
    assert u_prices == sorted(u_prices)

    # Edit & Remove seller listing
    pid = prod["product_id"]
    upd = api_client.put(
        f"/api/products/{pid}",
        headers={"Authorization": f"Bearer {token}"},
        json={"expected_price": 750, "condition": "Very Good"},
    )
    assert upd.status_code == 200
    assert upd.json()["product"]["expected_price"] == 750

    rem = api_client.delete(
        f"/api/products/{pid}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rem.status_code == 200
    missing = api_client.get(f"/api/products/{pid}")
    assert missing.status_code == 404
