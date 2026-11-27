from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.restaurant import Restaurant, RestaurantSettings
from app.schemas.restaurant import (
    RestaurantSettingsResponse, RestaurantSettingsUpdate,
    RestaurantResponse, RestaurantUpdate
)
from app.dependencies.auth import require_admin

router = APIRouter(prefix="/api/settings", tags=["Restaurant Settings"])

@router.get("", response_model=RestaurantSettingsResponse)
def get_restaurant_settings(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    settings = db.query(RestaurantSettings).filter(
        RestaurantSettings.restaurant_id == current_user.restaurant_id
    ).first()
    if not settings:
        settings = RestaurantSettings(
            restaurant_id=current_user.restaurant_id,
            gst_percentage=5.00,
            service_charge_percentage=2.50,
            currency_symbol="₹"
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings

@router.put("", response_model=RestaurantSettingsResponse)
def update_restaurant_settings(
    payload: RestaurantSettingsUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    settings = db.query(RestaurantSettings).filter(
        RestaurantSettings.restaurant_id == current_user.restaurant_id
    ).first()
    if not settings:
        settings = RestaurantSettings(restaurant_id=current_user.restaurant_id)
        db.add(settings)

    if payload.gst_percentage is not None:
        settings.gst_percentage = payload.gst_percentage
    if payload.service_charge_percentage is not None:
        settings.service_charge_percentage = payload.service_charge_percentage
    if payload.enable_coupons is not None:
        settings.enable_coupons = payload.enable_coupons
    if payload.allow_table_ordering is not None:
        settings.allow_table_ordering = payload.allow_table_ordering
    if payload.opening_time is not None:
        settings.opening_time = payload.opening_time
    if payload.closing_time is not None:
        settings.closing_time = payload.closing_time
    if payload.auto_deduct_inventory is not None:
        settings.auto_deduct_inventory = payload.auto_deduct_inventory
    if payload.currency_symbol is not None:
        settings.currency_symbol = payload.currency_symbol
    if payload.contact_phone is not None:
        settings.contact_phone = payload.contact_phone
    if payload.contact_email is not None:
        settings.contact_email = payload.contact_email
    if payload.address is not None:
        settings.address = payload.address

    db.commit()
    db.refresh(settings)
    return settings
