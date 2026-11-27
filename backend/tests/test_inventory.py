import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_inventory_management_and_deduction():
    # 1. Admin login
    admin_login = client.post("/api/auth/login", json={
        "email": "manager@charcoal.com",
        "password": "Manager@1234"
    })
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Kitchen login
    kitchen_login = client.post("/api/auth/login", json={
        "email": "chef@charcoal.com",
        "password": "Chef@1234"
    })
    kitchen_token = kitchen_login.json()["access_token"]
    kitchen_headers = {"Authorization": f"Bearer {kitchen_token}"}

    # 3. Create raw inventory item
    create_res = client.post("/api/inventory", json={
        "name": "Artisan Mozzarella Cheese",
        "sku": "SKU-MOZZ-99",
        "current_stock": 50.0,
        "minimum_stock": 10.0,
        "unit": "kg",
        "cost_per_unit": 450.00
    }, headers=admin_headers)
    assert create_res.status_code == 200
    item = create_res.json()
    item_id = item["id"]
    assert item["name"] == "Artisan Mozzarella Cheese"
    assert float(item["current_stock"]) == 50.0

    # 4. Adjust stock manually (positive)
    adj_res = client.post(f"/api/inventory/{item_id}/adjust", json={
        "quantity_delta": 15.0,
        "transaction_type": "restock",
        "notes": "Weekly vendor delivery"
    }, headers=kitchen_headers)
    assert adj_res.status_code == 200
    assert float(adj_res.json()["current_stock"]) == 65.0

    # 5. Prevent negative stock adjustment
    neg_res = client.post(f"/api/inventory/{item_id}/adjust", json={
        "quantity_delta": -100.0,
        "transaction_type": "wastage",
        "notes": "Excessive drop test"
    }, headers=kitchen_headers)
    assert neg_res.status_code == 400

    # 6. Check transactions history
    tx_res = client.get(f"/api/inventory/transactions/{item_id}", headers=kitchen_headers)
    assert tx_res.status_code == 200
    txs = tx_res.json()
    assert len(txs) > 0

