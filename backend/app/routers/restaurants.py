from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.restaurant import Restaurant
from app.schemas.restaurant import RestaurantResponse, RestaurantUpdate
from app.dependencies.auth import require_admin

router = APIRouter(prefix="/api/restaurants", tags=["Restaurant Management"])

@router.get("/current", response_model=RestaurantResponse)
def get_current_restaurant(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(Restaurant.id == current_user.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return restaurant

@router.put("/current", response_model=RestaurantResponse)
def update_current_restaurant(
    payload: RestaurantUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(Restaurant.id == current_user.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if payload.name is not None:
        restaurant.name = payload.name
    if payload.description is not None:
        restaurant.description = payload.description
    if payload.phone is not None:
        restaurant.phone = payload.phone
    if payload.email is not None:
        restaurant.email = payload.email
    if payload.address is not None:
        restaurant.address = payload.address
    if payload.logo_url is not None:
        restaurant.logo_url = payload.logo_url
    if payload.currency is not None:
        restaurant.currency = payload.currency
    if payload.currency_symbol is not None:
        restaurant.currency_symbol = payload.currency_symbol

    db.commit()
    db.refresh(restaurant)
    return restaurant
