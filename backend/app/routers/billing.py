import datetime
from typing import List, Optional
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.table import RestaurantTable, TableSession, TableStatus
from app.models.restaurant import Restaurant, RestaurantSettings
from app.models.order import Order, OrderStatus, PaymentStatus, OrderStatusHistory
from app.models.waiter import WaiterCall, WaiterCallStatus
from app.models.billing import Payment, PaymentMethod, Coupon
from app.schemas.billing import (
    PaymentCreate, PaymentResponse, BillCalculationRequest,
    BillBreakdownResponse, SplitBillRequest
)
from app.services.invoice_service import generate_order_invoice_pdf
from app.dependencies.auth import get_current_user, require_staff
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/billing", tags=["Billing & Invoices"])

@router.get("/table/{table_token}/bill")
def get_table_live_bill(table_token: str, db: Session = Depends(get_db)):
    """
    Retrieves the aggregated current bill for the active session of a table.
    """
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == table_token,
        RestaurantTable.is_active == True
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Invalid table token")

    restaurant = db.query(Restaurant).filter(Restaurant.id == table.restaurant_id).first()
    settings = db.query(RestaurantSettings).filter(RestaurantSettings.restaurant_id == table.restaurant_id).first()

    # Find orders in current active session
    active_session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()

    orders_query = db.query(Order).filter(
        Order.table_id == table.id,
        Order.status != OrderStatus.CANCELLED
    )
    if active_session:
        orders_query = orders_query.filter(Order.session_id == active_session.id)

    orders = orders_query.all()

    subtotal = sum([o.subtotal for o in orders], Decimal("0.00"))
    discount = sum([o.discount_amount for o in orders], Decimal("0.00"))
    tax = sum([o.tax_amount for o in orders], Decimal("0.00"))
    service = sum([o.service_charge for o in orders], Decimal("0.00"))
    tip = sum([o.tip_amount for o in orders], Decimal("0.00"))
    total = sum([o.total_amount for o in orders], Decimal("0.00"))

    # Paid vs unpaid
    paid_orders = [o for o in orders if o.payment_status == PaymentStatus.PAID]
    paid_amount = sum([o.total_amount for o in paid_orders], Decimal("0.00"))
    pending_amount = total - paid_amount

    # Flatten items for invoice display
    all_items = []
    for o in orders:
        for it in o.items:
            all_items.append({
                "order_number": o.order_number,
                "item_name": it.item_name,
                "variant_name": it.variant_name,
                "quantity": it.quantity,
                "unit_price": float(it.unit_price),
                "subtotal": float(it.subtotal),
                "spice_level": it.spice_level,
                "addons": [a.addon_name for a in it.addons]
            })

    return {
        "restaurant_name": restaurant.name if restaurant else "SmartDine",
        "currency_symbol": restaurant.currency_symbol if restaurant else "₹",
        "table_number": table.table_number,
        "session_id": active_session.id if active_session else None,
        "orders_count": len(orders),
        "order_ids": [o.id for o in orders],
        "latest_order_id": orders[-1].id if orders else None,
        "items": all_items,
        "subtotal": float(subtotal),
        "discount_amount": float(discount),
        "tax_amount": float(tax),
        "service_charge": float(service),
        "tip_amount": float(tip),
        "total_amount": float(total),
        "paid_amount": float(paid_amount),
        "pending_amount": float(pending_amount),
        "is_fully_paid": pending_amount <= Decimal("0.00") and len(orders) > 0
    }

@router.post("/split")
def calculate_split_bill(payload: SplitBillRequest):
    if payload.split_count <= 0:
        raise HTTPException(status_code=400, detail="Split count must be at least 1")

    equal_amount = round(payload.total_amount / Decimal(payload.split_count), 2)
    splits = [float(equal_amount)] * payload.split_count
    # Adjust rounding discrepancy on last person
    remainder = payload.total_amount - (equal_amount * Decimal(payload.split_count))
    splits[-1] = float(equal_amount + remainder)

    return {
        "total_amount": float(payload.total_amount),
        "split_count": payload.split_count,
        "per_person_amount": float(equal_amount),
        "splits": splits
    }

@router.post("/pay", response_model=PaymentResponse)
async def process_payment(payload: PaymentCreate, db: Session = Depends(get_db)):
    """
    Records a payment transaction (Cash, Card, UPI, Online simulated).
    Updates order and table session payment statuses.
    """
    target_orders = []
    restaurant_id = None
    table = None

    if payload.order_id:
        order = db.query(Order).filter(Order.id == payload.order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        target_orders.append(order)
        restaurant_id = order.restaurant_id
        table = order.table
    elif payload.table_token:
        table = db.query(RestaurantTable).filter(RestaurantTable.qr_code_token == payload.table_token).first()
        if not table:
            raise HTTPException(status_code=404, detail="Invalid table token")
        restaurant_id = table.restaurant_id
        session = db.query(TableSession).filter(
            TableSession.table_id == table.id,
            TableSession.status == "active"
        ).first()
        if session:
            target_orders = db.query(Order).filter(
                Order.session_id == session.id,
                Order.payment_status == PaymentStatus.UNPAID
            ).all()
        else:
            target_orders = db.query(Order).filter(
                Order.table_id == table.id,
                Order.payment_status == PaymentStatus.UNPAID
            ).all()

    if not restaurant_id:
        raise HTTPException(status_code=400, detail="Could not determine restaurant for payment")

    # Create payment record
    payment = Payment(
        restaurant_id=restaurant_id,
        order_id=target_orders[0].id if len(target_orders) == 1 else None,
        session_id=target_orders[0].session_id if target_orders else None,
        amount=payload.amount,
        tip_amount=payload.tip_amount,
        payment_method=payload.payment_method,
        payment_status="completed",
        transaction_reference=payload.transaction_reference or f"TXN-{payload.payment_method.upper()}-{Decimal(payload.amount):.0f}"
    )
    db.add(payment)

    # Mark orders as paid & sync customer details
    c_name = payload.customer_name
    c_phone = payload.customer_phone
    c_email = payload.customer_email

    if not c_name and target_orders:
        c_name = target_orders[0].customer_name
    if not c_phone and target_orders:
        c_phone = target_orders[0].customer_phone
    if not c_email and target_orders:
        c_email = target_orders[0].customer_email

    if not c_name or c_name == "Guest Customer":
        c_name = "Valued Customer"

    for o in target_orders:
        o.payment_status = PaymentStatus.PAID
        if o.status == OrderStatus.SERVED:
            o.status = OrderStatus.COMPLETED
        if payload.tip_amount and payload.tip_amount > 0:
            o.tip_amount = payload.tip_amount
            o.total_amount += payload.tip_amount
        if payload.customer_name:
            o.customer_name = payload.customer_name
        if payload.customer_phone:
            o.customer_phone = payload.customer_phone
        if payload.customer_email:
            o.customer_email = payload.customer_email

    # Update session paid amount, close session, and free table
    sess = (target_orders[0].session if target_orders and target_orders[0].session else None)
    if not sess and table:
        sess = db.query(TableSession).filter(
            TableSession.table_id == table.id,
            TableSession.status == "active"
        ).first()
    if sess:
        sess.paid_amount = Decimal(sess.paid_amount or 0) + Decimal(payload.amount)
        sess.status = "closed"
        sess.closed_at = datetime.datetime.utcnow()
        if payload.customer_name:
            sess.customer_name = payload.customer_name
        if payload.customer_phone:
            sess.customer_phone = payload.customer_phone
        if payload.customer_email:
            sess.customer_email = payload.customer_email

    if table:
        table.status = TableStatus.AVAILABLE
        # Resolve any active bill/assistance waiter calls for this table
        db.query(WaiterCall).filter(
            WaiterCall.table_id == table.id,
            WaiterCall.status.in_([WaiterCallStatus.PENDING, WaiterCallStatus.ACKNOWLEDGED])
        ).update(
            {
                WaiterCall.status: WaiterCallStatus.COMPLETED,
                WaiterCall.resolved_at: datetime.datetime.utcnow()
            },
            synchronize_session=False
        )

    db.commit()
    db.refresh(payment)

    restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    rest_name = restaurant.name if restaurant else "SmartDine"
    tbl_name = table.table_number if table else "Table"
    invoice_num = f"INV-{payment.id:05d}"

    notification_msg = (
        f"Dear {c_name}, your bill #{invoice_num} of ₹{float(payment.amount):.2f} "
        f"at {rest_name} ({tbl_name}) has been successfully paid! 🧾✨ "
        f"Thank you for dining with us. Hope you enjoyed your meal! "
        f"Aapka aana hamare liye khushi ki baat thi, dobara zaroor aaiyega! 🙏😊"
    )

    if c_phone:
        print(f"[SMS Gateway] Dispatched SMS to {c_phone}: {notification_msg}")
    if c_email:
        print(f"[Email Gateway] Dispatched Email to {c_email}: Subject: Paid Invoice #{invoice_num} from {rest_name}")

    payment.customer_name = c_name
    payment.customer_phone = c_phone
    payment.customer_email = c_email
    payment.invoice_number = invoice_num
    payment.notification_message = notification_msg
    payment.sms_sent = bool(c_phone)
    payment.email_sent = bool(c_email)

    event_data = {
        "payment_id": payment.id,
        "amount": float(payment.amount),
        "payment_method": payment.payment_method,
        "table_number": table.table_number if table else "N/A",
        "orders_paid": [o.order_number for o in target_orders],
        "invoice_number": invoice_num,
        "customer_name": c_name
    }
    await ws_manager.broadcast_to_restaurant(restaurant_id, "payment_completed", event_data)
    if table:
        await ws_manager.broadcast_to_table(table.id, "payment_completed", event_data)
        await ws_manager.broadcast_to_restaurant(
            restaurant_id,
            "table_status_updated",
            {"table_id": table.id, "table_number": table.table_number, "status": table.status}
        )

    return payment

@router.get("/orders/{order_id}/invoice-pdf")
def download_order_invoice_pdf(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    restaurant = db.query(Restaurant).filter(Restaurant.id == order.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    pdf_bytes = generate_order_invoice_pdf(order, restaurant)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Invoice_{order.order_number}.pdf"}
    )

@router.get("/table/{table_token}/invoice-pdf")
def download_table_invoice_pdf(table_token: str, db: Session = Depends(get_db)):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == table_token,
        RestaurantTable.is_active == True
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Invalid table token")

    restaurant = db.query(Restaurant).filter(Restaurant.id == table.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    # Find orders for this table
    active_session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()

    orders_query = db.query(Order).filter(
        Order.table_id == table.id,
        Order.status != OrderStatus.CANCELLED
    )
    if active_session:
        orders_query = orders_query.filter(Order.session_id == active_session.id)

    order = orders_query.order_by(Order.created_at.desc()).first()
    if not order:
        raise HTTPException(status_code=404, detail="No orders found for this table to generate invoice")

    pdf_bytes = generate_order_invoice_pdf(order, restaurant)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Invoice_Table_{table.table_number}.pdf"}
    )
