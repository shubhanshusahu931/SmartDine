from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.order import Order, OrderItem, OrderStatus, OrderStatusHistory
from app.models.table import RestaurantTable, TableStatus
from app.models.restaurant import RestaurantSettings
from app.schemas.order import OrderResponse
from app.dependencies.auth import require_kitchen
from app.websocket.manager import ws_manager
from app.services.inventory_service import deduct_inventory_for_order

router = APIRouter(prefix="/api/kitchen", tags=["Kitchen Display System (KDS)"])

class RejectReasonPayload(BaseModel):
    reason: str

@router.get("/orders", response_model=List[OrderResponse])
def get_kitchen_active_orders(
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    orders = db.query(Order).filter(
        Order.restaurant_id == current_user.restaurant_id,
        Order.status.in_([OrderStatus.PENDING, OrderStatus.ACCEPTED, OrderStatus.PREPARING, OrderStatus.READY])
    ).order_by(Order.created_at.asc()).all()

    for o in orders:
        if o.table:
            o.table_number = o.table.table_number
    return orders

@router.post("/orders/{order_id}/accept")
async def accept_order(
    order_id: int,
    prep_time: int = 20,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == current_user.restaurant_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = OrderStatus.ACCEPTED
    order.estimated_prep_time = prep_time
    
    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=old_status,
        new_status=OrderStatus.ACCEPTED,
        changed_by_user_id=current_user.id,
        notes=f"Order accepted by Kitchen Staff ({current_user.full_name}). Prep time: {prep_time}m."
    )
    db.add(history)
    db.commit()

    event_data = {
        "order_id": order.id,
        "order_number": order.order_number,
        "table_id": order.table_id,
        "table_number": order.table.table_number if order.table else "N/A",
        "status": order.status,
        "estimated_prep_time": order.estimated_prep_time
    }
    await ws_manager.broadcast_to_restaurant(order.restaurant_id, "order_accepted", event_data)
    await ws_manager.broadcast_to_order(order.id, "order_accepted", event_data)
    if order.table_id:
        await ws_manager.broadcast_to_table(order.table_id, "order_accepted", event_data)

    return {"message": "Order accepted", "order_id": order.id, "status": order.status}

@router.post("/orders/{order_id}/start-preparing")
async def start_preparing_order(
    order_id: int,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == current_user.restaurant_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = OrderStatus.PREPARING
    if order.table:
        order.table.status = TableStatus.PREPARING

    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=old_status,
        new_status=OrderStatus.PREPARING,
        changed_by_user_id=current_user.id,
        notes=f"Preparation started by {current_user.full_name}."
    )
    db.add(history)

    # Automatic inventory deduction
    settings = db.query(RestaurantSettings).filter(RestaurantSettings.restaurant_id == order.restaurant_id).first()
    if not settings or settings.auto_deduct_inventory:
        deduct_inventory_for_order(order, db)

    db.commit()

    event_data = {
        "order_id": order.id,
        "order_number": order.order_number,
        "table_id": order.table_id,
        "table_number": order.table.table_number if order.table else "N/A",
        "status": order.status
    }
    await ws_manager.broadcast_to_restaurant(order.restaurant_id, "order_preparing", event_data)
    await ws_manager.broadcast_to_order(order.id, "order_preparing", event_data)
    if order.table_id:
        await ws_manager.broadcast_to_table(order.table_id, "order_preparing", event_data)

    return {"message": "Order preparation started", "order_id": order.id, "status": order.status}

@router.post("/orders/{order_id}/ready")
async def mark_order_ready(
    order_id: int,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == current_user.restaurant_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = OrderStatus.READY
    if order.table:
        order.table.status = TableStatus.READY

    # Mark all items ready
    for it in order.items:
        it.status = "ready"

    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=old_status,
        new_status=OrderStatus.READY,
        changed_by_user_id=current_user.id,
        notes=f"Order marked READY for serving by {current_user.full_name}."
    )
    db.add(history)
    db.commit()

    event_data = {
        "order_id": order.id,
        "order_number": order.order_number,
        "table_id": order.table_id,
        "table_number": order.table.table_number if order.table else "N/A",
        "status": order.status
    }
    # Waiter alert priority
    await ws_manager.broadcast_to_restaurant(
        restaurant_id=order.restaurant_id,
        event="order_ready",
        data=event_data,
        target_roles=["waiter", "restaurant_admin"]
    )
    await ws_manager.broadcast_to_order(order.id, "order_ready", event_data)
    if order.table_id:
        await ws_manager.broadcast_to_table(order.table_id, "order_ready", event_data)

    return {"message": "Order is ready for serving", "order_id": order.id, "status": order.status}

@router.post("/orders/{order_id}/reject")
async def reject_order(
    order_id: int,
    payload: RejectReasonPayload,
    current_user: User = Depends(require_kitchen),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == current_user.restaurant_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = OrderStatus.CANCELLED
    order.cancel_reason = payload.reason

    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=old_status,
        new_status=OrderStatus.CANCELLED,
        changed_by_user_id=current_user.id,
        notes=f"Order rejected by kitchen. Reason: {payload.reason}"
    )
    db.add(history)
    db.commit()

    event_data = {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "cancel_reason": payload.reason
    }
    await ws_manager.broadcast_to_restaurant(order.restaurant_id, "order_cancelled", event_data)
    await ws_manager.broadcast_to_order(order.id, "order_cancelled", event_data)

    return {"message": "Order rejected", "order_id": order.id, "status": order.status}
