import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_validate_valid_qr_token():
    # Table 1 token seeded
    token = "2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme"
    response = client.get(f"/api/qr/validate/{token}")
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert "restaurant" in data
    assert "table" in data
    assert data["table"]["table_number"] == "Table 1"
    assert "session" in data
    assert "settings" in data
    assert data["settings"]["gst_percentage"] == 5.0

def test_validate_invalid_qr_token():
    response = client.get("/api/qr/validate/non_existent_fake_token_12345")
    assert response.status_code == 404
