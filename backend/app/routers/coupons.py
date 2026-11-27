from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.billing import Coupon
from app.models.table import RestaurantTable
from app.schemas.billing import CouponCreate, CouponResponse
from app.dependencies.auth import require_admin

router = APIRouter(prefix="/api/coupons", tags=["Coupons & Discounts"])

@router.get("", response_model=List[CouponResponse])
def get_coupons(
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
        c = db.query(Coupon).first()
        target_rest_id = c.restaurant_id if c else None

    if not target_rest_id:
        return []

    return db.query(Coupon).filter(
        Coupon.restaurant_id == target_rest_id,
        Coupon.is_active == True
    ).all()

@router.post("", response_model=CouponResponse)
def create_coupon(
    payload: CouponCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    existing = db.query(Coupon).filter(
        Coupon.restaurant_id == current_user.restaurant_id,
        Coupon.code == payload.code.upper().strip()
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Coupon code already exists")

    coupon = Coupon(
        restaurant_id=current_user.restaurant_id,
        code=payload.code.upper().strip(),
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        min_order_value=payload.min_order_value,
        max_discount=payload.max_discount,
        valid_until=payload.valid_until,
        is_active=payload.is_active
    )
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return coupon

@router.put("/{coupon_id}/toggle")
def toggle_coupon(
    coupon_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    c = db.query(Coupon).filter(
        Coupon.id == coupon_id,
        Coupon.restaurant_id == current_user.restaurant_id
    ).first()
    if not c:
        raise HTTPException(status_code=404, detail="Coupon not found")

    c.is_active = not c.is_active
    db.commit()
    return {"message": f"Coupon is now {'active' if c.is_active else 'inactive'}", "is_active": c.is_active}

@router.delete("/{coupon_id}")
def delete_coupon(
    coupon_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    c = db.query(Coupon).filter(
        Coupon.id == coupon_id,
        Coupon.restaurant_id == current_user.restaurant_id
    ).first()
    if not c:
        raise HTTPException(status_code=404, detail="Coupon not found")

    db.delete(c)
    db.commit()
    return {"message": "Coupon deleted successfully"}
