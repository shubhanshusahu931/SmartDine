from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class WaiterCallCreate(BaseModel):
    table_token: str
    call_type: str = "waiter"  # waiter, water, cutlery, bill, assistance

class WaiterCallUpdate(BaseModel):
    status: str  # pending, acknowledged, completed

class WaiterCallResponse(BaseModel):
    id: int
    restaurant_id: int
    table_id: int
    table_number: Optional[str] = None
    session_id: Optional[int]
    call_type: str
    status: str
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
