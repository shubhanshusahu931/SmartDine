import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_rbac_and_data_isolation():
    # 1. Waiter login
    waiter_login = client.post("/api/auth/login", json={
        "email": "waiter@charcoal.com",
        "password": "Waiter@1234"
    })
    assert waiter_login.status_code == 200
    waiter_token = waiter_login.json()["access_token"]
    waiter_headers = {"Authorization": f"Bearer {waiter_token}"}

    # 2. Waiter tries to create a staff user (Only Admin allowed) -> 403 Forbidden
    unauthorized_res = client.post("/api/auth/users", json={
        "email": "hacker@test.com",
        "password": "Password@123",
        "full_name": "Unauthorized Staff",
        "role": "restaurant_admin"
    }, headers=waiter_headers)
    assert unauthorized_res.status_code == 403

    # 3. Waiter tries to access Settings update -> 403 Forbidden
    settings_res = client.put("/api/settings", json={
        "gst_percentage": 10.0
    }, headers=waiter_headers)
    assert settings_res.status_code == 403

    # 4. Request without token to protected staff endpoint -> 401 Unauthorized
    no_auth_res = client.get("/api/kitchen/orders")
    assert no_auth_res.status_code == 401

    # 5. Admin can access settings
    admin_login = client.post("/api/auth/login", json={
        "email": "manager@charcoal.com",
        "password": "Manager@1234"
    })
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    admin_settings_res = client.get("/api/settings", headers=admin_headers)
    assert admin_settings_res.status_code == 200
    assert "gst_percentage" in admin_settings_res.json()

