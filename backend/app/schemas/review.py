from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class ReviewCreate(BaseModel):
    order_id: Optional[int] = None
    table_token: Optional[str] = None
    food_rating: int = 5
    service_rating: int = 5
    comment: Optional[str] = None
    customer_name: Optional[str] = "Guest"

class ReviewResponse(BaseModel):
    id: int
    restaurant_id: int
    order_id: Optional[int]
    table_id: Optional[int]
    food_rating: int
    service_rating: int
    comment: Optional[str]
    customer_name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
