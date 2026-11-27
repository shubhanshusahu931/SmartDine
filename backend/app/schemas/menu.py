from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    icon_name: str = "utensils"
    display_order: int = 0
    is_active: bool = True

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    icon_name: Optional[str] = None
    display_order: Optional[int] = None
    is_active: Optional[bool] = None

class CategoryResponse(CategoryBase):
    id: int
    restaurant_id: int

    model_config = ConfigDict(from_attributes=True)

# Addons
class AddonBase(BaseModel):
    name: str
    price: Decimal = Decimal("0.00")
    is_available: bool = True

class AddonCreate(AddonBase):
    pass

class AddonUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[Decimal] = None
    is_available: Optional[bool] = None

class AddonResponse(AddonBase):
    id: int
    restaurant_id: int

    model_config = ConfigDict(from_attributes=True)

# Variants
class VariantBase(BaseModel):
    name: str
    price_adjustment: Decimal = Decimal("0.00")
    is_default: bool = False

class VariantCreate(VariantBase):
    pass

class VariantResponse(VariantBase):
    id: int
    menu_item_id: int

    model_config = ConfigDict(from_attributes=True)

# Menu Items
class MenuItemBase(BaseModel):
    category_id: int
    name: str
    description: Optional[str] = None
    base_price: Decimal
    is_veg: bool = True
    is_available: bool = True
    is_bestseller: bool = False
    image_url: Optional[str] = None
    preparation_time_minutes: int = 15

class MenuItemCreate(MenuItemBase):
    addon_ids: Optional[List[int]] = []
    variants: Optional[List[VariantCreate]] = []
    new_addons: Optional[List[AddonCreate]] = []

class MenuItemUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = None
    description: Optional[str] = None
    base_price: Optional[Decimal] = None
    is_veg: Optional[bool] = None
    is_available: Optional[bool] = None
    is_bestseller: Optional[bool] = None
    image_url: Optional[str] = None
    preparation_time_minutes: Optional[int] = None
    addon_ids: Optional[List[int]] = None
    new_addons: Optional[List[AddonCreate]] = None
    variants: Optional[List[VariantCreate]] = None

class MenuItemResponse(MenuItemBase):
    id: int
    restaurant_id: int
    variants: List[VariantResponse] = []
    addons: List[AddonResponse] = []

    model_config = ConfigDict(from_attributes=True)
