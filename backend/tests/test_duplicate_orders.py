import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_duplicate_order_rejection():
    token = "2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme"

    # Get a menu item
    menu_res = client.get("/api/menu")
    first_item = menu_res.json()[0]

    order_payload = {
        "table_token": token,
        "customer_name": "Rapid Click Customer",
        "items": [
            {
                "menu_item_id": first_item["id"],
                "quantity": 1,
                "spice_level": "Mild"
            }
        ]
    }

    # First submission
    res1 = client.post("/api/orders", json=order_payload)
    assert res1.status_code == 200

    # Immediate second identical submission -> 409 Conflict
    res2 = client.post("/api/orders", json=order_payload)
    assert res2.status_code == 409
    assert "Duplicate order detected" in res2.json()["detail"]

