from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class TableCreate(BaseModel):
    table_number: str
    capacity: int = 4
    floor: str = "Main Dining Area"

class TableUpdate(BaseModel):
    table_number: Optional[str] = None
    capacity: Optional[int] = None
    floor: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None

class TableResponse(BaseModel):
    id: int
    restaurant_id: int
    table_number: str
    capacity: int
    floor: str
    qr_code_token: str
    qr_image_path: Optional[str]
    status: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SessionResponse(BaseModel):
    id: int
    restaurant_id: int
    table_id: int
    session_token: str
    status: str
    started_at: datetime
    closed_at: Optional[datetime] = None
    total_amount: Decimal
    paid_amount: Decimal
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_email: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class CustomerSessionUpdate(BaseModel):
    customer_name: str
    customer_phone: str
    customer_email: Optional[str] = None

class ReservationCreate(BaseModel):
    restaurant_id: Optional[int] = None
    customer_name: str
    customer_phone: str
    customer_email: Optional[str] = None
    guests_count: int = 2
    reservation_date: str
    reservation_time: str
    floor: Optional[str] = None
    special_requests: Optional[str] = None

class ReservationStatusUpdate(BaseModel):
    status: str
    table_id: Optional[int] = None

class ReservationResponse(BaseModel):
    id: int
    restaurant_id: int
    table_id: Optional[int] = None
    table_number: Optional[str] = None
    booking_code: str
    customer_name: str
    customer_phone: str
    customer_email: Optional[str] = None
    guests_count: int
    reservation_date: str
    reservation_time: str
    special_requests: Optional[str] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
