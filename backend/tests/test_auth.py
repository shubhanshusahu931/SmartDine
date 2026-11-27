import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_login_success():
    response = client.post("/api/auth/login", json={
        "email": "manager@charcoal.com",
        "password": "Manager@1234"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "restaurant_admin"
    assert data["token_type"] == "bearer"

def test_login_invalid_password():
    response = client.post("/api/auth/login", json={
        "email": "manager@charcoal.com",
        "password": "WrongPassword999"
    })
    assert response.status_code == 401

def test_get_current_user_profile():
    login_res = client.post("/api/auth/login", json={
        "email": "chef@charcoal.com",
        "password": "Chef@1234"
    })
    token = login_res.json()["access_token"]
    
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    user = res.json()
    assert user["email"] == "chef@charcoal.com"
    assert user["role"] == "kitchen_staff"
