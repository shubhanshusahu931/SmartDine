from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.table import RestaurantTable
from app.models.review import Review
from app.schemas.review import ReviewCreate, ReviewResponse
from app.dependencies.auth import require_admin

router = APIRouter(prefix="/api/reviews", tags=["Reviews & Customer Feedback"])

@router.post("", response_model=ReviewResponse)
def submit_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    restaurant_id = None
    table_id = None

    if payload.table_token:
        table = db.query(RestaurantTable).filter(RestaurantTable.qr_code_token == payload.table_token).first()
        if table:
            restaurant_id = table.restaurant_id
            table_id = table.id

    if not restaurant_id:
        rev = db.query(Review).first()
        restaurant_id = rev.restaurant_id if rev else 1

    review = Review(
        restaurant_id=restaurant_id,
        order_id=payload.order_id,
        table_id=table_id,
        food_rating=payload.food_rating,
        service_rating=payload.service_rating,
        comment=payload.comment,
        customer_name=payload.customer_name or "Guest"
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review

@router.get("", response_model=List[ReviewResponse])
def get_reviews(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return db.query(Review).filter(
        Review.restaurant_id == current_user.restaurant_id
    ).order_by(Review.created_at.desc()).limit(100).all()
