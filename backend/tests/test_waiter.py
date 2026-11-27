import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_waiter_call_lifecycle_and_table_reset():
    token = "2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme"

    # 1. Customer calls waiter for water
    call_res = client.post("/api/waiter/calls", json={
        "table_token": token,
        "call_type": "water",
        "notes": "Still water please"
    })
    assert call_res.status_code == 200
    call_data = call_res.json()
    assert call_data["status"] == "pending"
    assert call_data["call_type"] == "water"
    call_id = call_data["id"]

    # 2. Waiter logs in
    waiter_login = client.post("/api/auth/login", json={
        "email": "waiter@charcoal.com",
        "password": "Waiter@1234"
    })
    assert waiter_login.status_code == 200
    waiter_token = waiter_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {waiter_token}"}

    # 3. Waiter gets floor plan & calls
    calls_res = client.get("/api/waiter/calls", headers=headers)
    assert calls_res.status_code == 200
    active_calls = calls_res.json()
    assert any(c["id"] == call_id for c in active_calls)

    # 4. Waiter acknowledges call
    ack_res = client.put(f"/api/waiter/calls/{call_id}/acknowledge", headers=headers)
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "acknowledged"

    # 5. Waiter completes call
    comp_res = client.put(f"/api/waiter/calls/{call_id}/complete", headers=headers)
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"

    # 6. Waiter checks floor tables
    tables_res = client.get("/api/waiter/tables", headers=headers)
    assert tables_res.status_code == 200
    tables = tables_res.json()
    assert len(tables) > 0

    # 7. Waiter resets table clean & available
    t1 = next(t for t in tables if t["table_number"] == "Table 1")
    reset_res = client.post(f"/api/waiter/tables/{t1['id']}/reset", headers=headers)
    assert reset_res.status_code == 200
    assert reset_res.json()["status"] == "available"

