import datetime
import random
from typing import List, Optional
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.table import RestaurantTable, TableSession, TableStatus
from app.models.menu import MenuItem, FoodVariant, FoodAddon
from app.models.restaurant import Restaurant, RestaurantSettings
from app.models.order import Order, OrderItem, OrderItemAddon, OrderStatusHistory, OrderStatus, PaymentStatus
from app.models.billing import Coupon
from app.schemas.order import OrderCreate, OrderResponse, OrderStatusUpdate, ItemStatusUpdate
from app.schemas.billing import BillCalculationRequest, BillBreakdownResponse
from app.dependencies.auth import get_current_user, require_staff, require_kitchen, require_admin
from app.websocket.manager import ws_manager
from app.services.inventory_service import deduct_inventory_for_order

router = APIRouter(prefix="/api/orders", tags=["Orders & Ordering"])

def calculate_cart_totals(
    db: Session,
    restaurant_id: int,
    items_data: list,
    coupon_code: Optional[str] = None,
    tip_amount: Decimal = Decimal("0.00")
):
    subtotal = Decimal("0.00")
    processed_items = []

    for item_input in items_data:
        m_item = db.query(MenuItem).filter(
            MenuItem.id == item_input.menu_item_id,
            MenuItem.restaurant_id == restaurant_id
        ).first()

        if not m_item:
            raise HTTPException(status_code=400, detail=f"Menu item ID {item_input.menu_item_id} not found")
        if not m_item.is_available:
            raise HTTPException(status_code=400, detail=f"'{m_item.name}' is currently unavailable")

        unit_price = Decimal(m_item.base_price)
        variant_name = None

        if item_input.variant_id:
            variant = db.query(FoodVariant).filter(
                FoodVariant.id == item_input.variant_id,
                FoodVariant.menu_item_id == m_item.id
            ).first()
            if variant:
                variant_name = variant.name
                unit_price += Decimal(variant.price_adjustment)

        addon_objects = []
        addons_total = Decimal("0.00")
        if item_input.addon_ids:
            for aid in item_input.addon_ids:
                addon = db.query(FoodAddon).filter(
                    FoodAddon.id == aid,
                    FoodAddon.restaurant_id == restaurant_id,
                    FoodAddon.is_available == True
                ).first()
                if addon:
                    addon_objects.append(addon)
                    addons_total += Decimal(addon.price)

        line_subtotal = (unit_price + addons_total) * Decimal(item_input.quantity)
        subtotal += line_subtotal

        processed_items.append({
            "menu_item": m_item,
            "variant_id": item_input.variant_id,
            "variant_name": variant_name,
            "unit_price": unit_price + addons_total,
            "quantity": item_input.quantity,
            "subtotal": line_subtotal,
            "spice_level": getattr(item_input, "spice_level", "Medium"),
            "special_instructions": getattr(item_input, "special_instructions", None),
            "addons": addon_objects
        })

    # Coupon validation
    discount_amount = Decimal("0.00")
    applied_coupon_message = None
    if coupon_code:
        coupon = db.query(Coupon).filter(
            Coupon.restaurant_id == restaurant_id,
            Coupon.code == coupon_code.upper().strip(),
            Coupon.is_active == True
        ).first()
        if coupon:
            if subtotal >= coupon.min_order_value:
                if coupon.discount_type == "percentage":
                    discount_amount = (subtotal * Decimal(coupon.discount_value)) / Decimal("100.00")
                    if coupon.max_discount and discount_amount > coupon.max_discount:
                        discount_amount = Decimal(coupon.max_discount)
                else:
                    discount_amount = Decimal(coupon.discount_value)
                applied_coupon_message = f"Coupon '{coupon.code}' applied successfully!"
            else:
                applied_coupon_message = f"Minimum order value for coupon is ₹{coupon.min_order_value}"

    discount_amount = min(discount_amount, subtotal)
    taxable_amount = subtotal - discount_amount

    # Settings: GST & Service Charge
    settings = db.query(RestaurantSettings).filter(RestaurantSettings.restaurant_id == restaurant_id).first()
    gst_percent = Decimal(settings.gst_percentage if settings else 5.0)
    service_percent = Decimal(settings.service_charge_percentage if settings else 2.5)

    tax_amount = round((taxable_amount * gst_percent) / Decimal("100.00"), 2)
    service_charge = round((taxable_amount * service_percent) / Decimal("100.00"), 2)
    total_amount = round(taxable_amount + tax_amount + service_charge + Decimal(tip_amount or 0), 2)

    return {
        "subtotal": subtotal,
        "discount_amount": discount_amount,
        "taxable_amount": taxable_amount,
        "gst_percentage": gst_percent,
        "gst_amount": tax_amount,
        "service_charge_percentage": service_percent,
        "service_charge_amount": service_charge,
        "tip_amount": Decimal(tip_amount or 0),
        "total_amount": total_amount,
        "applied_coupon_message": applied_coupon_message,
        "processed_items": processed_items
    }

@router.post("/calculate", response_model=BillBreakdownResponse)
def calculate_cart_bill(payload: OrderCreate, db: Session = Depends(get_db)):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == payload.table_token,
        RestaurantTable.is_active == True
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Invalid table token")

    totals = calculate_cart_totals(
        db=db,
        restaurant_id=table.restaurant_id,
        items_data=payload.items,
        coupon_code=payload.coupon_code
    )

    rest = db.query(Restaurant).filter(Restaurant.id == table.restaurant_id).first()
    curr = rest.currency_symbol if rest else "₹"

    return {
        "subtotal": totals["subtotal"],
        "discount_amount": totals["discount_amount"],
        "taxable_amount": totals["taxable_amount"],
        "gst_percentage": totals["gst_percentage"],
        "gst_amount": totals["gst_amount"],
        "service_charge_percentage": totals["service_charge_percentage"],
        "service_charge_amount": totals["service_charge_amount"],
        "tip_amount": totals["tip_amount"],
        "total_amount": totals["total_amount"],
        "currency_symbol": curr,
        "coupon_code": payload.coupon_code,
        "applied_coupon_message": totals["applied_coupon_message"]
    }

@router.post("", response_model=OrderResponse)
async def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == payload.table_token,
        RestaurantTable.is_active == True
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Invalid table token. Table not found.")

    if not payload.items:
        raise HTTPException(status_code=400, detail="Cannot place an empty order.")

    # Table session
    session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()
    if not session:
        session = TableSession(restaurant_id=table.restaurant_id, table_id=table.id, status="active")
        db.add(session)
        db.commit()
        db.refresh(session)

    # Server-side price calculation
    totals = calculate_cart_totals(
        db=db,
        restaurant_id=table.restaurant_id,
        items_data=payload.items,
        coupon_code=payload.coupon_code
    )

    # Duplicate order prevention: check if identical order was submitted within last 5 seconds
    five_sec_ago = datetime.datetime.utcnow() - datetime.timedelta(seconds=5)
    recent_order = db.query(Order).filter(
        Order.table_id == table.id,
        Order.created_at >= five_sec_ago,
        Order.subtotal == totals["subtotal"],
        Order.status == OrderStatus.PENDING
    ).first()
    if recent_order:
        raise HTTPException(
            status_code=409,
            detail="Duplicate order detected. An identical order was already placed seconds ago."
        )

    # Generate unique order number
    now_str = datetime.datetime.utcnow().strftime("%Y%m%d")
    rnd_num = random.randint(1000, 9999)
    order_number = f"ORD-{now_str}-{rnd_num}"

    # Calculate max prep time
    prep_time = max([item["menu_item"].preparation_time_minutes for item in totals["processed_items"]] or [20])

    order = Order(
        order_number=order_number,
        restaurant_id=table.restaurant_id,
        table_id=table.id,
        session_id=session.id,
        customer_name=payload.customer_name or "Guest Customer",
        customer_phone=payload.customer_phone,
        customer_email=payload.customer_email,
        status=OrderStatus.PENDING,
        special_instructions=payload.special_instructions,
        subtotal=totals["subtotal"],
        tax_amount=totals["gst_amount"],
        service_charge=totals["service_charge_amount"],
        discount_amount=totals["discount_amount"],
        tip_amount=Decimal("0.00"),
        total_amount=totals["total_amount"],
        payment_status=PaymentStatus.UNPAID,
        estimated_prep_time=prep_time
    )
    db.add(order)

    # Sync customer info to session
    if session:
        if payload.customer_name and payload.customer_name != "Guest Customer":
            session.customer_name = payload.customer_name
        if payload.customer_phone:
            session.customer_phone = payload.customer_phone
        if payload.customer_email:
            session.customer_email = payload.customer_email

    db.commit()
    db.refresh(order)

    # Add items & snapshot addons
    for p_item in totals["processed_items"]:
        o_item = OrderItem(
            order_id=order.id,
            menu_item_id=p_item["menu_item"].id,
            variant_id=p_item["variant_id"],
            item_name=p_item["menu_item"].name,
            variant_name=p_item["variant_name"],
            unit_price=p_item["unit_price"],
            quantity=p_item["quantity"],
            subtotal=p_item["subtotal"],
            spice_level=p_item["spice_level"],
            special_instructions=p_item["special_instructions"],
            status="pending"
        )
        db.add(o_item)
        db.commit()
        db.refresh(o_item)

        for addon in p_item["addons"]:
            o_addon = OrderItemAddon(
                order_item_id=o_item.id,
                addon_id=addon.id,
                addon_name=addon.name,
                addon_price=addon.price
            )
            db.add(o_addon)

    # Order history log
    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=None,
        new_status=OrderStatus.PENDING,
        notes="Order placed by customer via QR menu."
    )
    db.add(history)

    # Update Table status
    table.status = TableStatus.ORDERING
    session.total_amount = Decimal(session.total_amount or 0) + order.total_amount
    db.commit()
    db.refresh(order)

    # Real-time WebSocket dispatch to Kitchen and Waiter
    order_data = {
        "order_id": order.id,
        "order_number": order.order_number,
        "table_id": table.id,
        "table_number": table.table_number,
        "status": order.status,
        "total_amount": float(order.total_amount),
        "items_count": len(order.items),
        "items": [
            {
                "name": it.item_name,
                "variant": it.variant_name,
                "quantity": it.quantity,
                "spice": it.spice_level,
                "instructions": it.special_instructions,
                "addons": [a.addon_name for a in it.addons]
            } for it in order.items
        ],
        "created_at": order.created_at.isoformat()
    }

    await ws_manager.broadcast_to_restaurant(
        restaurant_id=table.restaurant_id,
        event="new_order",
        data=order_data,
        target_roles=["kitchen_staff", "restaurant_admin", "waiter"]
    )
    await ws_manager.broadcast_to_table(table.id, "new_order", order_data)

    return order

@router.get("", response_model=List[OrderResponse])
def list_orders(
    status: Optional[str] = None,
    table_id: Optional[int] = None,
    payment_status: Optional[str] = None,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    query = db.query(Order).filter(Order.restaurant_id == current_user.restaurant_id)
    if status:
        query = query.filter(Order.status == status)
    if table_id:
        query = query.filter(Order.table_id == table_id)
    if payment_status:
        query = query.filter(Order.payment_status == payment_status)

    orders = query.order_by(Order.created_at.desc()).limit(100).all()
    # attach table_number for response
    for o in orders:
        if o.table:
            o.table_number = o.table.table_number
    return orders

@router.get("/{order_id}", response_model=OrderResponse)
def get_order_details(
    order_id: int,
    table_token: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Order).filter(Order.id == order_id)
    order = query.first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.table:
        order.table_number = order.table.table_number

    return order

@router.put("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == current_user.restaurant_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = payload.status

    if payload.estimated_prep_time is not None:
        order.estimated_prep_time = payload.estimated_prep_time
    if payload.cancel_reason:
        order.cancel_reason = payload.cancel_reason

    # If kitchen accepted and auto inventory deduction enabled
    settings = db.query(RestaurantSettings).filter(RestaurantSettings.restaurant_id == order.restaurant_id).first()
    if payload.status == OrderStatus.PREPARING and old_status != OrderStatus.PREPARING:
        if settings and settings.auto_deduct_inventory:
            try:
                deduct_inventory_for_order(order, db)
            except Exception as e:
                pass

    # Update table status accordingly
    if order.table:
        if payload.status == OrderStatus.PREPARING:
            order.table.status = TableStatus.PREPARING
        elif payload.status == OrderStatus.READY:
            order.table.status = TableStatus.READY
        elif payload.status == OrderStatus.SERVED:
            order.table.status = TableStatus.OCCUPIED

    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=old_status,
        new_status=payload.status,
        changed_by_user_id=current_user.id,
        notes=payload.notes or f"Status changed to {payload.status} by {current_user.full_name}"
    )
    db.add(history)
    db.commit()
    db.refresh(order)

    if order.table:
        order.table_number = order.table.table_number

    # Map status to event name
    event_name = f"order_{payload.status}"
    event_data = {
        "order_id": order.id,
        "order_number": order.order_number,
        "table_id": order.table_id,
        "table_number": order.table.table_number if order.table else "N/A",
        "status": order.status,
        "estimated_prep_time": order.estimated_prep_time
    }

    await ws_manager.broadcast_to_restaurant(
        restaurant_id=order.restaurant_id,
        event=event_name,
        data=event_data
    )
    await ws_manager.broadcast_to_order(order.id, event_name, event_data)
    if order.table_id:
        await ws_manager.broadcast_to_table(order.table_id, event_name, event_data)

    return order

@router.put("/{order_id}/items/{item_id}/status")
async def update_item_status(
    order_id: int,
    item_id: int,
    payload: ItemStatusUpdate,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    item = db.query(OrderItem).filter(
        OrderItem.id == item_id,
        OrderItem.order_id == order_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Order item not found")

    item.status = payload.status
    db.commit()

    return {"message": f"Item status updated to {payload.status}", "item_id": item.id, "status": item.status}
