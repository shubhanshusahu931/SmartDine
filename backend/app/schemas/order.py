from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class OrderItemAddonCreate(BaseModel):
    addon_id: int

class OrderItemAddonResponse(BaseModel):
    id: int
    addon_id: Optional[int]
    addon_name: str
    addon_price: Decimal

    model_config = ConfigDict(from_attributes=True)

class OrderItemCreate(BaseModel):
    menu_item_id: int
    variant_id: Optional[int] = None
    quantity: int = 1
    spice_level: str = "Medium"  # Mild, Medium, Hot, Inferno
    addon_ids: Optional[List[int]] = []
    special_instructions: Optional[str] = None

class OrderItemResponse(BaseModel):
    id: int
    menu_item_id: Optional[int]
    variant_id: Optional[int]
    item_name: str
    variant_name: Optional[str]
    unit_price: Decimal
    quantity: int
    subtotal: Decimal
    spice_level: str
    special_instructions: Optional[str]
    status: str
    addons: List[OrderItemAddonResponse] = []

    model_config = ConfigDict(from_attributes=True)

class OrderCreate(BaseModel):
    table_token: str
    customer_name: Optional[str] = "Guest Customer"
    customer_phone: Optional[str] = None
    customer_email: Optional[str] = None
    special_instructions: Optional[str] = None
    coupon_code: Optional[str] = None
    items: List[OrderItemCreate]

class OrderStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None
    estimated_prep_time: Optional[int] = None
    cancel_reason: Optional[str] = None

class ItemStatusUpdate(BaseModel):
    status: str

class OrderStatusHistoryResponse(BaseModel):
    id: int
    previous_status: Optional[str]
    new_status: str
    notes: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    id: int
    order_number: str
    restaurant_id: int
    table_id: Optional[int]
    table_number: Optional[str] = None
    session_id: Optional[int]
    customer_name: str
    customer_phone: Optional[str]
    customer_email: Optional[str] = None
    status: str
    cancel_reason: Optional[str]
    special_instructions: Optional[str]
    subtotal: Decimal
    tax_amount: Decimal
    service_charge: Decimal
    discount_amount: Decimal
    tip_amount: Decimal
    total_amount: Decimal
    payment_status: str
    estimated_prep_time: int
    created_at: datetime
    items: List[OrderItemResponse] = []
    history: List[OrderStatusHistoryResponse] = []

    model_config = ConfigDict(from_attributes=True)
