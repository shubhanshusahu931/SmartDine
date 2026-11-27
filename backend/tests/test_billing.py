import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_split_bill_calculation():
    response = client.post("/api/billing/split", json={
        "total_amount": 1050.00,
        "split_count": 3
    })
    assert response.status_code == 200
    data = response.json()
    assert data["per_person_amount"] == 350.00
    assert len(data["splits"]) == 3
    assert sum(data["splits"]) == 1050.00

def test_table_bill_aggregation():
    token = "2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme"
    response = client.get(f"/api/billing/table/{token}/bill")
    assert response.status_code == 200
    data = response.json()
    assert "subtotal" in data
    assert "tax_amount" in data
    assert "service_charge" in data
    assert "total_amount" in data
    assert "pending_amount" in data

def test_download_invoice_pdf():
    # Order 1 was created during seeding
    response = client.get("/api/billing/orders/1/invoice-pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert len(response.content) > 1000  # valid PDF bytes
