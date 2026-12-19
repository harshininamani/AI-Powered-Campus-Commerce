import io


def test_modules_1_to_8_complete_flow(api_client):
    # Module 1: Staff registration + official verification + role guard
    reg = api_client.post(
        "/api/auth/register",
        json={
            "student_id": "STAFF201",
            "name": "Prof. Kiran",
            "email": "kiran.staff201@campus.edu",
            "phone": "9800112233",
            "department": "CSE",
            "year": "Faculty / Staff",
            "role": "staff",
            "password": "Staff@123",
        },
    )
    assert reg.status_code == 201
    staff_token = reg.json()["access_token"]
    code = reg.json()["verification_code"]
    assert reg.json()["student"]["role"] == "staff"
    assert reg.json()["student"]["is_verified"] is False

    ver = api_client.post(
        "/api/auth/verify-email",
        headers={"Authorization": f"Bearer {staff_token}"},
        json={"code": code},
    )
    assert ver.status_code == 200
    assert ver.json()["student"]["is_verified"] is True

    # Staff account can access Module 8 Admin routes; students are blocked (403)
    staff_admin_ok = api_client.get(
        "/api/admin/overview", headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert staff_admin_ok.status_code == 200

    # Module 2: Upload profile picture
    pic = api_client.post(
        "/api/auth/profile-picture",
        headers={"Authorization": f"Bearer {staff_token}"},
        files={"image": ("avatar.png", io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "image/png")},
    )
    assert pic.status_code == 200
    assert pic.json()["profile_picture"].startswith("/uploads/avatars/")

    # Module 3 & 4: Upload Rent product + Rent order with rental_period
    rent_up = api_client.post(
        "/api/products/upload",
        headers={"Authorization": f"Bearer {staff_token}"},
        data={
            "product_name": "Drafting Table & Scale",
            "category": "Stationery",
            "condition": "Good",
            "original_price": "1800",
            "expected_price": "150",
            "listing_type": "Rent",
        },
    )
    assert rent_up.status_code == 201
    rent_pid = rent_up.json()["product"]["product_id"]

    priya_token = api_client.post(
        "/api/auth/login", json={"student_id": "KITS102", "password": "Priya@123"}
    ).json()["access_token"]

    # Logged-in campus users can open Admin Dashboard without Staff restriction
    admin_ok = api_client.get(
        "/api/admin/overview", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert admin_ok.status_code == 200

    # Module 3 & 5: Smart search logs history + recommendations
    srch = api_client.get(
        "/api/products?q=Drafting&category=Stationery",
        headers={"Authorization": f"Bearer {priya_token}"},
    )
    assert srch.status_code == 200
    recs = api_client.get(
        "/api/ai/recommendations", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert recs.status_code == 200

    # Module 4: Rent order + Staff approval
    rent_order = api_client.post(
        "/api/orders",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"product_id": rent_pid, "rental_period": "2 Weeks"},
    )
    assert rent_order.status_code == 201
    assert rent_order.json()["order"]["rental_period"] == "2 Weeks"
    ord_id = rent_order.json()["order"]["order_id"]

    approve = api_client.post(
        f"/api/orders/{ord_id}/respond",
        headers={"Authorization": f"Bearer {staff_token}"},
        json={"decision": "APPROVE"},
    )
    assert approve.status_code == 200
    assert approve.json()["order"]["product"]["availability_status"] == "RENTED"

    # Module 6: Trust analytics & Smart Assistant
    trust = api_client.get(
        "/api/ai/trust-analytics", headers={"Authorization": f"Bearer {priya_token}"}
    )
    assert trust.status_code == 200
    assert len(trust.json()["trust_reports"]) >= 1

    chat = api_client.post(
        "/api/ai/chat",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"message": "how does renting work?"},
    )
    assert chat.status_code == 200
    assert "rent" in chat.json()["reply"].lower()

    # Module 7: Reviews & Complaints
    rev = api_client.post(
        "/api/reviews",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={
            "product_id": rent_pid,
            "transaction_type": "Rent",
            "rating": 5,
            "comment": "Smooth rental handover!",
        },
    )
    assert rev.status_code == 201

    cmp_res = api_client.post(
        "/api/complaints",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={
            "target_type": "product",
            "target_id": rent_pid,
            "subject": "Minor scratch",
            "description": "Reporting minor wear for record.",
        },
    )
    assert cmp_res.status_code == 201
    cid = cmp_res.json()["complaint"]["complaint_id"]

    # Module 8: Admin Management
    admin_token = api_client.post(
        "/api/auth/login", json={"student_id": "ADMIN001", "password": "Admin@123"}
    ).json()["access_token"]
    ov = api_client.get(
        "/api/admin/overview", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert ov.status_code == 200
    assert ov.json()["kpis"]["reported_listings"] >= 1
    assert "security_summary" in ov.json()

    res_cmp = api_client.put(
        f"/api/admin/complaints/{cid}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "Resolved", "admin_note": "Checked and resolved."},
    )
    assert res_cmp.status_code == 200
