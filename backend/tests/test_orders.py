import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_calculate_cart_and_place_order():
    token = "2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme"
    
    # 1. Fetch menu to get item id
    menu_res = client.get("/api/menu")
    items = menu_res.json()
    first_item = items[0]
    
    # 2. Test server-side cart bill calculation
    calc_res = client.post("/api/orders/calculate", json={
        "table_token": token,
        "coupon_code": "WELCOME20",
        "items": [
            {
                "menu_item_id": first_item["id"],
                "quantity": 2,
                "spice_level": "Hot"
            }
        ]
    })
    assert calc_res.status_code == 200
    bill = calc_res.json()
    assert float(bill["subtotal"]) > 0
    assert float(bill["gst_amount"]) > 0
    assert float(bill["total_amount"]) > 0

    # 3. Create real order
    order_res = client.post("/api/orders", json={
        "table_token": token,
        "customer_name": "QA Test Customer",
        "customer_phone": "+91 99999 88888",
        "special_instructions": "Make it extra crispy please",
        "coupon_code": "WELCOME20",
        "items": [
            {
                "menu_item_id": first_item["id"],
                "quantity": 2,
                "spice_level": "Hot"
            }
        ]
    })
    assert order_res.status_code == 200
    order = order_res.json()
    assert "order_number" in order
    assert order["status"] == "pending"
    assert len(order["items"]) == 1
    assert order["customer_name"] == "QA Test Customer"

    # 4. Kitchen accepts order
    kitchen_login = client.post("/api/auth/login", json={
        "email": "chef@charcoal.com",
        "password": "Chef@1234"
    })
    chef_token = kitchen_login.json()["access_token"]
    
    accept_res = client.post(
        f"/api/kitchen/orders/{order['id']}/accept",
        headers={"Authorization": f"Bearer {chef_token}"}
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"
