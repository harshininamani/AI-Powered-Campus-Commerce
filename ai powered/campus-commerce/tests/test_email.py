def test_dynamic_email_receiver_and_logging(api_client):
    rahul_token = api_client.post(
        "/api/auth/login", json={"student_id": "KITS101", "password": "Rahul@123"}
    ).json()["access_token"]
    priya_token = api_client.post(
        "/api/auth/login", json={"student_id": "KITS102", "password": "Priya@123"}
    ).json()["access_token"]

    # Rahul uploads an item and Priya orders it -> triggers dynamic email to Rahul
    up = api_client.post(
        "/api/products/upload",
        headers={"Authorization": f"Bearer {rahul_token}"},
        data={
            "product_name": "Engineering Drawing Kit",
            "category": "Books",
            "condition": "Good",
            "original_price": "900",
            "expected_price": "500",
            "listing_type": "Sell",
        },
    )
    assert up.status_code == 201
    pid = up.json()["product"]["product_id"]

    order = api_client.post(
        "/api/orders",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"product_id": pid},
    )
    assert order.status_code == 201
    assert order.json()["email_log"]["receiver_email"] == "rahul.kits101@campus.edu"

    logs_res = api_client.get(
        "/api/emails/logs", headers={"Authorization": f"Bearer {rahul_token}"}
    )
    assert logs_res.status_code == 200
    logs = logs_res.json()["email_logs"]
    assert any(l["receiver_email"] == "rahul.kits101@campus.edu" for l in logs)

    notif_res = api_client.get(
        "/api/notifications", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert notif_res.status_code == 200
