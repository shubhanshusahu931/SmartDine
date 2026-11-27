from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.table import RestaurantTable
from app.models.menu import MenuCategory
from app.schemas.menu import CategoryCreate, CategoryUpdate, CategoryResponse
from app.dependencies.auth import require_admin, get_current_user

router = APIRouter(prefix="/api/categories", tags=["Menu Categories"])

@router.get("", response_model=List[CategoryResponse])
def get_categories(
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
        # Default to first restaurant if none given
        first_cat = db.query(MenuCategory).first()
        if first_cat:
            target_rest_id = first_cat.restaurant_id
        else:
            return []

    return db.query(MenuCategory).filter(
        MenuCategory.restaurant_id == target_rest_id,
        MenuCategory.is_active == True
    ).order_by(MenuCategory.display_order, MenuCategory.name).all()

@router.post("", response_model=CategoryResponse)
def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    category = MenuCategory(
        restaurant_id=current_user.restaurant_id,
        name=payload.name,
        description=payload.description,
        icon_name=payload.icon_name,
        display_order=payload.display_order,
        is_active=payload.is_active
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category

@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    cat = db.query(MenuCategory).filter(
        MenuCategory.id == category_id,
        MenuCategory.restaurant_id == current_user.restaurant_id
    ).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    if payload.name is not None:
        cat.name = payload.name
    if payload.description is not None:
        cat.description = payload.description
    if payload.icon_name is not None:
        cat.icon_name = payload.icon_name
    if payload.display_order is not None:
        cat.display_order = payload.display_order
    if payload.is_active is not None:
        cat.is_active = payload.is_active

    db.commit()
    db.refresh(cat)
    return cat

@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    cat = db.query(MenuCategory).filter(
        MenuCategory.id == category_id,
        MenuCategory.restaurant_id == current_user.restaurant_id
    ).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    db.delete(cat)
    db.commit()
    return {"message": "Category deleted successfully"}
