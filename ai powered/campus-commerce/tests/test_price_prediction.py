def test_dataset_training_and_prediction(api_client):
    from ml_models.generate_dataset import generate_dataset
    from ml_models.train_model import train_price_model
    from ml_models.price_prediction import predict_resale_price

    path, count = generate_dataset()
    assert count >= 500
    metrics = train_price_model(path)
    assert metrics["cleaned_records"] >= 500
    assert metrics["r2_score"] > 0.70

    pred = predict_resale_price(
        category="Calculators",
        condition="Good",
        original_price=1400,
        product_age_months=8,
        usage_level="Moderate",
        expected_price=900,
    )
    assert pred["ai_predicted_price"] > 0
    assert pred["estimated_price_range"]["min"] <= pred["ai_predicted_price"] <= pred["estimated_price_range"]["max"]

    login = api_client.post("/api/auth/login", json={"student_id": "KITS101", "password": "Rahul@123"})
    token = login.json()["access_token"]
    resp = api_client.post(
        "/api/ai/predict-price",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "category": "Calculators",
            "condition": "Good",
            "original_price": 1400,
            "product_age_months": 8,
            "expected_price": 900,
        },
    )
    assert resp.status_code == 200
    assert "ai_predicted_price" in resp.json()

    import io
    img_resp = api_client.post(
        "/api/ai/predict-from-image",
        headers={"Authorization": f"Bearer {token}"},
        files={"image": ("casio_calculator.png", io.BytesIO(b"\x89PNG\r\n\x1a\nfakeimg"), "image/png")},
    )
    assert img_resp.status_code == 200
    img_data = img_resp.json()
    assert img_data["detected"]["category"] == "Stationery & Study Supplies"
    assert img_data["ai_predicted_price"] > 0
    assert img_data["condition_baseline_pct"] == "55–70%"

    jfif_resp = api_client.post(
        "/api/ai/predict-from-image",
        headers={"Authorization": f"Bearer {token}"},
        files={"image": ("download.jfif", io.BytesIO(b"\xff\xd8\xff\xe0fakejfif"), "image/jpeg")},
    )
    assert jfif_resp.status_code == 200
    up_avif = api_client.post(
        "/api/products/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "product_name": "Casio Scientific Calculator",
            "category": "Electronics",
            "condition": "Good",
            "original_price": "1500",
            "expected_price": "1050",
        },
        files={"image": ("calc.avif", io.BytesIO(b"\x00\x00\x00\x1cftypavif"), "image/avif")},
    )
    assert up_avif.status_code == 201
    assert up_avif.json()["product"]["product_image"].endswith(".avif")
