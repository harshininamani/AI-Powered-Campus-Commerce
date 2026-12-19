def test_demo_student_login_and_profile(api_client):
    res = api_client.post("/api/auth/login", json={"student_id": "KITS101", "password": "Rahul@123"})
    assert res.status_code == 200
    data = res.json()
    assert data["student"]["student_id"] == "KITS101"
    token = data["access_token"]

    me = api_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["student"]["email"] == "rahul.kits101@campus.edu"

    upd = api_client.put(
        "/api/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"phone": "9998887776", "year": "4th Year"},
    )
    assert upd.status_code == 200
    assert upd.json()["student"]["phone"] == "9998887776"


def test_register_new_student_and_duplicate_blocked(api_client):
    payload = {
        "student_id": "KITS199",
        "name": "Meera Joshi",
        "email": "meera.kits199@campus.edu",
        "phone": "9123456789",
        "department": "CSE",
        "year": "2nd Year",
        "password": "Meera@123",
    }
    res = api_client.post("/api/auth/register", json=payload)
    assert res.status_code == 201
    assert res.json()["student"]["student_id"] == "KITS199"

    dup = api_client.post("/api/auth/register", json=payload)
    assert dup.status_code == 400


def test_rejects_imperfect_and_canonical_duplicate_emails(api_client):
    base = {
        "name": "Email Check Student",
        "phone": "9123456780",
        "department": "CSE",
        "year": "2nd Year",
        "password": "Password@123",
    }

    # Reject typo / fake / '+' alias emails
    for idx, bad_email in enumerate([
        "bad@gmail.con",
        "fake@example.com",
        "disposable@mailinator.com",
        "user+test@gmail.com",
        "bad..dots@gmail.com",
    ]):
        res = api_client.post(
            "/api/auth/register",
            json={**base, "student_id": f"KITS80{idx}", "email": bad_email},
        )
        assert res.status_code in (400, 422), f"Expected rejection for {bad_email}"

    # Register valid Gmail and verify dot-variant duplicate is blocked
    ok = api_client.post(
        "/api/auth/register",
        json={**base, "student_id": "KITS810", "email": "sanjay.kumar@gmail.com"},
    )
    assert ok.status_code == 201

    dot_dup = api_client.post(
        "/api/auth/register",
        json={**base, "student_id": "KITS811", "email": "sanjaykumar@gmail.com"},
    )
    assert dot_dup.status_code == 400
    assert "Duplicate" in dot_dup.json()["detail"]


def test_email_login_and_password_reset_flow(api_client):
    forgot = api_client.post(
        "/api/auth/forgot-password", json={"email": "priya.kits102@campus.edu"}
    )
    assert forgot.status_code == 200
    data = forgot.json()
    otp = data["demo_otp"]
    assert len(otp) == 6 and otp.isdigit()
    assert data["masked_phone"].endswith("1234")

    # Wrong OTP rejected
    bad_otp = api_client.post(
        "/api/auth/reset-password",
        json={
            "email": "priya.kits102@campus.edu",
            "otp": "000000",
            "new_password": "PriyaNew@123",
            "confirm_password": "PriyaNew@123",
        },
    )
    assert bad_otp.status_code == 400

    reset = api_client.post(
        "/api/auth/reset-password",
        json={
            "email": "priya.kits102@campus.edu",
            "otp": otp,
            "new_password": "PriyaNew@123",
            "confirm_password": "PriyaNew@123",
        },
    )
    assert reset.status_code == 200
    assert reset.json()["access_token"]

    # OTP is single-use
    reuse = api_client.post(
        "/api/auth/reset-password",
        json={
            "email": "priya.kits102@campus.edu",
            "otp": otp,
            "new_password": "PriyaNew@123",
            "confirm_password": "PriyaNew@123",
        },
    )
    assert reuse.status_code == 400

    # Sign in using email and new password, then restore Priya@123 for remaining tests
    email_login = api_client.post(
        "/api/auth/login",
        json={"student_id": "priya.kits102@campus.edu", "password": "PriyaNew@123"},
    )
    assert email_login.status_code == 200

    restore_otp = api_client.post(
        "/api/auth/forgot-password", json={"email": "priya.kits102@campus.edu"}
    ).json()["demo_otp"]
    api_client.post(
        "/api/auth/reset-password",
        json={
            "email": "priya.kits102@campus.edu",
            "otp": restore_otp,
            "new_password": "Priya@123",
            "confirm_password": "Priya@123",
        },
    )


def test_users_csv_export_with_login_audit_and_bcrypt_hash(api_client, tmp_path):
    import csv
    from app.services.user_csv_export import sync_users_csv

    out_file = tmp_path / "registered_users_test.csv"
    sync_users_csv(str(out_file))
    assert out_file.exists()
    with open(out_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 5
    rahul = next(r for r in rows if r["student_id"] == "KITS101")
    assert rahul["password_hash"].startswith("$2")
    assert "Rahul@123" not in rahul["password_hash"]
    assert int(rahul["login_count"]) >= 1
    assert rahul["last_login_at"] != ""
