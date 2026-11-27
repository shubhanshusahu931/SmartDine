import os
import uuid
import shutil
from typing import List, Optional
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.config import settings
from app.models.user import User
from app.models.table import RestaurantTable
from app.models.menu import MenuItem, MenuCategory, FoodVariant, FoodAddon, MenuItemAddon
from app.schemas.menu import (
    MenuItemCreate, MenuItemUpdate, MenuItemResponse,
    AddonCreate, AddonUpdate, AddonResponse,
    VariantCreate, VariantResponse
)
from app.dependencies.auth import require_admin

router = APIRouter(prefix="/api/menu", tags=["Menu & Dishes"])

def format_menu_item_response(item: MenuItem) -> dict:
    addons = [assoc.addon for assoc in item.item_addons if assoc.addon and assoc.addon.is_available]
    return {
        "id": item.id,
        "restaurant_id": item.restaurant_id,
        "category_id": item.category_id,
        "name": item.name,
        "description": item.description,
        "base_price": item.base_price,
        "is_veg": item.is_veg,
        "is_available": item.is_available,
        "is_bestseller": item.is_bestseller,
        "image_url": item.image_url,
        "preparation_time_minutes": item.preparation_time_minutes,
        "variants": [
            {
                "id": v.id,
                "menu_item_id": v.menu_item_id,
                "name": v.name,
                "price_adjustment": v.price_adjustment,
                "is_default": v.is_default
            } for v in item.variants
        ],
        "addons": [
            {
                "id": a.id,
                "restaurant_id": a.restaurant_id,
                "name": a.name,
                "price": a.price,
                "is_available": a.is_available
            } for a in addons
        ]
    }

@router.get("", response_model=List[MenuItemResponse])
def get_menu(
    restaurant_id: Optional[int] = None,
    table_token: Optional[str] = None,
    category_id: Optional[int] = None,
    veg_only: Optional[bool] = None,
    bestseller_only: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    target_rest_id = restaurant_id
    if table_token:
        tbl = db.query(RestaurantTable).filter(RestaurantTable.qr_code_token == table_token).first()
        if tbl:
            target_rest_id = tbl.restaurant_id

    if not target_rest_id:
        first_item = db.query(MenuItem).first()
        if first_item:
            target_rest_id = first_item.restaurant_id
        else:
            return []

    query = db.query(MenuItem).filter(MenuItem.restaurant_id == target_rest_id)

    if category_id:
        query = query.filter(MenuItem.category_id == category_id)
    if veg_only:
        query = query.filter(MenuItem.is_veg == True)
    if bestseller_only:
        query = query.filter(MenuItem.is_bestseller == True)
    if search:
        query = query.filter(MenuItem.name.ilike(f"%{search}%"))

    items = query.order_by(MenuItem.category_id, MenuItem.name).all()
    return [format_menu_item_response(i) for i in items]

@router.get("/addons", response_model=List[AddonResponse])
def get_addons(
    restaurant_id: Optional[int] = None,
    table_token: Optional[str] = None,
    db: Session = Depends(get_db)
):
    target_rest_id = restaurant_id
    if table_token:
        tbl = db.query(RestaurantTable).filter(RestaurantTable.qr_code_token == table_token).first()
        if tbl:
            target_rest_id = tbl.restaurant_id

    if not target_rest_id:
        first_addon = db.query(FoodAddon).first()
        if first_addon:
            target_rest_id = first_addon.restaurant_id
        else:
            return []

    return db.query(FoodAddon).filter(
        FoodAddon.restaurant_id == target_rest_id,
        FoodAddon.is_available == True
    ).all()

@router.post("/addons", response_model=AddonResponse)
def create_addon(
    payload: AddonCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    addon = FoodAddon(
        restaurant_id=current_user.restaurant_id,
        name=payload.name,
        price=payload.price,
        is_available=payload.is_available
    )
    db.add(addon)
    db.commit()
    db.refresh(addon)
    return addon

@router.delete("/addons/{addon_id}")
def delete_addon(
    addon_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    addon = db.query(FoodAddon).filter(
        FoodAddon.id == addon_id,
        FoodAddon.restaurant_id == current_user.restaurant_id
    ).first()
    if not addon:
        raise HTTPException(status_code=404, detail="Addon not found")
    
    # Remove associations
    db.query(MenuItemAddon).filter(MenuItemAddon.addon_id == addon_id).delete()
    db.delete(addon)
    db.commit()
    return {"message": "Addon deleted successfully"}

@router.get("/{item_id}", response_model=MenuItemResponse)
def get_menu_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return format_menu_item_response(item)

@router.post("", response_model=MenuItemResponse)
def create_menu_item(
    payload: MenuItemCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    item = MenuItem(
        restaurant_id=current_user.restaurant_id,
        category_id=payload.category_id,
        name=payload.name,
        description=payload.description,
        base_price=payload.base_price,
        is_veg=payload.is_veg,
        is_available=payload.is_available,
        is_bestseller=payload.is_bestseller,
        image_url=payload.image_url,
        preparation_time_minutes=payload.preparation_time_minutes
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    # Add variants
    if payload.variants:
        for v in payload.variants:
            variant = FoodVariant(
                menu_item_id=item.id,
                name=v.name,
                price_adjustment=v.price_adjustment,
                is_default=v.is_default
            )
            db.add(variant)

    # Associate existing addons
    if payload.addon_ids:
        for aid in payload.addon_ids:
            assoc = MenuItemAddon(menu_item_id=item.id, addon_id=aid)
            db.add(assoc)

    # Create & associate new custom addons on the fly
    if payload.new_addons:
        for na in payload.new_addons:
            new_addon = FoodAddon(
                restaurant_id=current_user.restaurant_id,
                name=na.name,
                price=na.price,
                is_available=na.is_available
            )
            db.add(new_addon)
            db.commit()
            db.refresh(new_addon)
            assoc = MenuItemAddon(menu_item_id=item.id, addon_id=new_addon.id)
            db.add(assoc)

    db.commit()
    db.refresh(item)
    return format_menu_item_response(item)

@router.put("/{item_id}", response_model=MenuItemResponse)
def update_menu_item(
    item_id: int,
    payload: MenuItemUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    item = db.query(MenuItem).filter(
        MenuItem.id == item_id,
        MenuItem.restaurant_id == current_user.restaurant_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    if payload.category_id is not None:
        item.category_id = payload.category_id
    if payload.name is not None:
        item.name = payload.name
    if payload.description is not None:
        item.description = payload.description
    if payload.base_price is not None:
        item.base_price = payload.base_price
    if payload.is_veg is not None:
        item.is_veg = payload.is_veg
    if payload.is_available is not None:
        item.is_available = payload.is_available
    if payload.is_bestseller is not None:
        item.is_bestseller = payload.is_bestseller
    if payload.image_url is not None:
        item.image_url = payload.image_url
    if payload.preparation_time_minutes is not None:
        item.preparation_time_minutes = payload.preparation_time_minutes

    if payload.addon_ids is not None:
        # replace addon associations
        db.query(MenuItemAddon).filter(MenuItemAddon.menu_item_id == item.id).delete()
        for aid in payload.addon_ids:
            db.add(MenuItemAddon(menu_item_id=item.id, addon_id=aid))

    if payload.new_addons:
        for na in payload.new_addons:
            new_addon = FoodAddon(
                restaurant_id=current_user.restaurant_id,
                name=na.name,
                price=na.price,
                is_available=na.is_available
            )
            db.add(new_addon)
            db.commit()
            db.refresh(new_addon)
            db.add(MenuItemAddon(menu_item_id=item.id, addon_id=new_addon.id))

    if payload.variants is not None:
        db.query(FoodVariant).filter(FoodVariant.menu_item_id == item.id).delete()
        for v in payload.variants:
            variant = FoodVariant(
                menu_item_id=item.id,
                name=v.name,
                price_adjustment=v.price_adjustment,
                is_default=v.is_default
            )
            db.add(variant)

    db.commit()
    db.refresh(item)
    return format_menu_item_response(item)

@router.delete("/{item_id}")
def delete_menu_item(
    item_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    item = db.query(MenuItem).filter(
        MenuItem.id == item_id,
        MenuItem.restaurant_id == current_user.restaurant_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    db.delete(item)
    db.commit()
    return {"message": "Menu item deleted successfully"}

@router.post("/upload-image")
async def upload_menu_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin)
):
    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Only JPG, PNG, and WebP are allowed."
        )

    filename = f"{uuid.uuid4().hex}{ext}"
    menu_upload_dir = os.path.join(settings.UPLOAD_DIR, "menu")
    os.makedirs(menu_upload_dir, exist_ok=True)
    file_path = os.path.join(menu_upload_dir, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {"image_url": f"/uploads/menu/{filename}"}
