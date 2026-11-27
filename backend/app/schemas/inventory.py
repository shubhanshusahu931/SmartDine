from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class InventoryItemBase(BaseModel):
    name: str
    sku: Optional[str] = None
    current_stock: Decimal = Decimal("0.00")
    minimum_stock: Decimal = Decimal("5.00")
    unit: str = "pcs"
    cost_per_unit: Decimal = Decimal("0.00")

class InventoryItemCreate(InventoryItemBase):
    pass

class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    current_stock: Optional[Decimal] = None
    minimum_stock: Optional[Decimal] = None
    unit: Optional[str] = None
    cost_per_unit: Optional[Decimal] = None

class InventoryItemResponse(InventoryItemBase):
    id: int
    restaurant_id: int
    last_restocked_at: Optional[datetime]
    created_at: datetime
    is_low_stock: bool = False

    model_config = ConfigDict(from_attributes=True)

class RecipeCreate(BaseModel):
    menu_item_id: int
    inventory_item_id: int
    quantity_required: Decimal

class RecipeResponse(BaseModel):
    id: int
    menu_item_id: int
    inventory_item_id: int
    inventory_item_name: Optional[str] = None
    quantity_required: Decimal
    unit: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class StockAdjustmentInput(BaseModel):
    quantity_delta: Decimal  # Positive to add, negative to deduct
    transaction_type: str = "adjustment"  # in, out, waste, adjustment
    notes: Optional[str] = None

class InventoryTransactionResponse(BaseModel):
    id: int
    inventory_item_id: int
    transaction_type: str
    quantity: Decimal
    reference_id: Optional[str]
    notes: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
