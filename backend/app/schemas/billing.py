from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class CouponBase(BaseModel):
    code: str
    discount_type: str = "percentage"  # percentage or flat
    discount_value: Decimal
    min_order_value: Decimal = Decimal("0.00")
    max_discount: Decimal = Decimal("500.00")
    valid_until: Optional[datetime] = None
    is_active: bool = True

class CouponCreate(CouponBase):
    pass

class CouponResponse(CouponBase):
    id: int
    restaurant_id: int
    valid_from: datetime

    model_config = ConfigDict(from_attributes=True)

class BillCalculationRequest(BaseModel):
    table_token: Optional[str] = None
    order_id: Optional[int] = None
    session_id: Optional[int] = None
    coupon_code: Optional[str] = None
    tip_amount: Optional[Decimal] = Decimal("0.00")

class BillBreakdownResponse(BaseModel):
    subtotal: Decimal
    discount_amount: Decimal
    taxable_amount: Decimal
    gst_percentage: Decimal
    gst_amount: Decimal
    service_charge_percentage: Decimal
    service_charge_amount: Decimal
    tip_amount: Decimal
    total_amount: Decimal
    currency_symbol: str = "₹"
    coupon_code: Optional[str] = None
    applied_coupon_message: Optional[str] = None

class PaymentCreate(BaseModel):
    order_id: Optional[int] = None
    session_id: Optional[int] = None
    table_token: Optional[str] = None
    payment_method: str = "cash"  # cash, card, upi, online
    amount: Decimal
    tip_amount: Decimal = Decimal("0.00")
    transaction_reference: Optional[str] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_email: Optional[str] = None

class PaymentResponse(BaseModel):
    id: int
    restaurant_id: int
    order_id: Optional[int] = None
    session_id: Optional[int] = None
    amount: Decimal
    tip_amount: Decimal
    payment_method: str
    payment_status: str
    transaction_reference: Optional[str] = None
    created_at: datetime
    # Customer and Notification payload
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_email: Optional[str] = None
    invoice_number: Optional[str] = None
    notification_message: Optional[str] = None
    sms_sent: bool = False
    email_sent: bool = False

    model_config = ConfigDict(from_attributes=True)

class SplitBillRequest(BaseModel):
    total_amount: Decimal
    split_count: int
    custom_splits: Optional[List[Decimal]] = None
