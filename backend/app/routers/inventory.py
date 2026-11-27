import datetime
from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.inventory import InventoryItem, Recipe, InventoryTransaction
from app.models.menu import MenuItem
from app.schemas.inventory import (
    InventoryItemCreate, InventoryItemUpdate, InventoryItemResponse,
    RecipeCreate, RecipeResponse, StockAdjustmentInput, InventoryTransactionResponse
)
from app.dependencies.auth import require_admin, require_kitchen

router = APIRouter(prefix="/api/inventory", tags=["Inventory Management"])

@router.get("", response_model=List[InventoryItemResponse])
def get_inventory(
    low_stock_only: Optional[bool] = None,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    query = db.query(InventoryItem).filter(InventoryItem.restaurant_id == current_user.restaurant_id)
    if low_stock_only:
        query = query.filter(InventoryItem.current_stock <= InventoryItem.minimum_stock)

    items = query.order_by(InventoryItem.name).all()
    res = []
    for it in items:
        resp = InventoryItemResponse.model_validate(it)
        resp.is_low_stock = bool(it.current_stock <= it.minimum_stock)
        res.append(resp)
    return res

@router.post("", response_model=InventoryItemResponse)
def create_inventory_item(
    payload: InventoryItemCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    item = InventoryItem(
        restaurant_id=current_user.restaurant_id,
        name=payload.name,
        sku=payload.sku,
        current_stock=payload.current_stock,
        minimum_stock=payload.minimum_stock,
        unit=payload.unit,
        cost_per_unit=payload.cost_per_unit,
        last_restocked_at=datetime.datetime.utcnow()
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@router.post("/{item_id}/adjust")
def adjust_stock(
    item_id: int,
    payload: StockAdjustmentInput,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    item = db.query(InventoryItem).filter(
        InventoryItem.id == item_id,
        InventoryItem.restaurant_id == current_user.restaurant_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    new_stock = item.current_stock + Decimal(payload.quantity_delta)
    if new_stock < 0:
        raise HTTPException(status_code=400, detail="Stock adjustment would result in negative quantity")

    item.current_stock = new_stock
    if payload.quantity_delta > 0:
        item.last_restocked_at = datetime.datetime.utcnow()

    tx = InventoryTransaction(
        inventory_item_id=item.id,
        transaction_type=payload.transaction_type,
        quantity=Decimal(payload.quantity_delta),
        reference_id=f"MANUAL-{current_user.id}",
        notes=payload.notes or f"Manual adjustment by {current_user.full_name}"
    )
    db.add(tx)
    db.commit()

    return {
        "message": "Stock adjusted successfully",
        "item_id": item.id,
        "current_stock": float(item.current_stock),
        "is_low_stock": item.current_stock <= item.minimum_stock
    }

@router.get("/transactions/{item_id}", response_model=List[InventoryTransactionResponse])
def get_item_transactions(
    item_id: int,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    item = db.query(InventoryItem).filter(
        InventoryItem.id == item_id,
        InventoryItem.restaurant_id == current_user.restaurant_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    return db.query(InventoryTransaction).filter(
        InventoryTransaction.inventory_item_id == item_id
    ).order_by(InventoryTransaction.created_at.desc()).limit(50).all()

@router.get("/recipes/{menu_item_id}", response_model=List[RecipeResponse])
def get_item_recipes(
    menu_item_id: int,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    recipes = db.query(Recipe).filter(Recipe.menu_item_id == menu_item_id).all()
    res = []
    for r in recipes:
        inv = db.query(InventoryItem).filter(InventoryItem.id == r.inventory_item_id).first()
        res.append({
            "id": r.id,
            "menu_item_id": r.menu_item_id,
            "inventory_item_id": r.inventory_item_id,
            "inventory_item_name": inv.name if inv else "Unknown",
            "quantity_required": r.quantity_required,
            "unit": inv.unit if inv else "pcs"
        })
    return res

@router.post("/recipes", response_model=RecipeResponse)
def link_recipe_ingredient(
    payload: RecipeCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    recipe = Recipe(
        menu_item_id=payload.menu_item_id,
        inventory_item_id=payload.inventory_item_id,
        quantity_required=payload.quantity_required
    )
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    inv = db.query(InventoryItem).filter(InventoryItem.id == recipe.inventory_item_id).first()
    return {
        "id": recipe.id,
        "menu_item_id": recipe.menu_item_id,
        "inventory_item_id": recipe.inventory_item_id,
        "inventory_item_name": inv.name if inv else "Unknown",
        "quantity_required": recipe.quantity_required,
        "unit": inv.unit if inv else "pcs"
    }

@router.delete("/recipes/{recipe_id}")
def delete_recipe(
    recipe_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    rec = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recipe not found")
    db.delete(rec)
    db.commit()
    return {"message": "Recipe link deleted"}
