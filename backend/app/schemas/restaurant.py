from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class RestaurantSettingsBase(BaseModel):
    gst_percentage: Decimal = Decimal("5.00")
    service_charge_percentage: Decimal = Decimal("2.50")
    enable_coupons: bool = True
    allow_table_ordering: bool = True
    opening_time: str = "09:00 AM"
    closing_time: str = "11:00 PM"
    auto_deduct_inventory: bool = True
    currency_symbol: str = "₹"
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    address: Optional[str] = None

class RestaurantSettingsUpdate(BaseModel):
    gst_percentage: Optional[Decimal] = None
    service_charge_percentage: Optional[Decimal] = None
    enable_coupons: Optional[bool] = None
    allow_table_ordering: Optional[bool] = None
    opening_time: Optional[str] = None
    closing_time: Optional[str] = None
    auto_deduct_inventory: Optional[bool] = None
    currency_symbol: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    address: Optional[str] = None

class RestaurantSettingsResponse(RestaurantSettingsBase):
    id: int
    restaurant_id: int

    model_config = ConfigDict(from_attributes=True)

class RestaurantBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    logo_url: Optional[str] = None
    currency: str = "INR"
    currency_symbol: str = "₹"

class RestaurantCreate(RestaurantBase):
    pass

class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    logo_url: Optional[str] = None
    currency: Optional[str] = None
    currency_symbol: Optional[str] = None
    is_active: Optional[bool] = None

class RestaurantResponse(RestaurantBase):
    id: int
    is_active: bool
    settings: Optional[RestaurantSettingsResponse] = None

    model_config = ConfigDict(from_attributes=True)
