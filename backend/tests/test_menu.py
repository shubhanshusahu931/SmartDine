import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_menu_categories():
    response = client.get("/api/categories")
    assert response.status_code == 200
    categories = response.json()
    assert len(categories) > 0
    cat_names = [c["name"] for c in categories]
    assert "Signature Bowls & Ramen" in cat_names

def test_get_menu_items():
    response = client.get("/api/menu")
    assert response.status_code == 200
    items = response.json()
    assert len(items) > 0
    item_names = [i["name"] for i in items]
    assert any("Volcano Tonkotsu" in name for name in item_names)

def test_menu_item_has_variants_and_addons():
    response = client.get("/api/menu")
    items = response.json()
    ramen = next(i for i in items if "Volcano Tonkotsu" in i["name"])
    assert "variants" in ramen
    assert len(ramen["variants"]) > 0
    assert "addons" in ramen
