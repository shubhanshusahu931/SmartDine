import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.table import RestaurantTable, TableSession, TableStatus
from app.models.order import Order, OrderStatus, OrderStatusHistory
from app.models.waiter import WaiterCall, WaiterCallStatus, WaiterCallType
from app.schemas.waiter import WaiterCallCreate, WaiterCallResponse, WaiterCallUpdate
from app.dependencies.auth import require_waiter, get_current_user
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/waiter", tags=["Waiter & Table Floor Management"])

@router.get("/tables")
def get_waiter_tables_floor(
    current_user: User = Depends(require_waiter),
    db: Session = Depends(get_db)
):
    """
    Returns visual floor plan overview with all tables, active orders, and pending alerts.
    """
    tables = db.query(RestaurantTable).filter(
        RestaurantTable.restaurant_id == current_user.restaurant_id,
        RestaurantTable.is_active == True
    ).order_by(RestaurantTable.table_number).all()

    result = []
    for t in tables:
        # Check active session and pending assistance calls
        active_call = db.query(WaiterCall).filter(
            WaiterCall.table_id == t.id,
            WaiterCall.status.in_([WaiterCallStatus.PENDING, WaiterCallStatus.ACKNOWLEDGED])
        ).first()

        # Check active orders on this table
        active_orders = db.query(Order).filter(
            Order.table_id == t.id,
            Order.status.in_([OrderStatus.PENDING, OrderStatus.ACCEPTED, OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED])
        ).order_by(Order.created_at.desc()).all()

        current_table_status = t.status
        if active_call and active_call.status == WaiterCallStatus.PENDING:
            current_table_status = TableStatus.NEEDS_ASSISTANCE
        elif any(o.status == OrderStatus.READY for o in active_orders):
            current_table_status = TableStatus.READY
        elif any(o.status == OrderStatus.PREPARING for o in active_orders):
            current_table_status = TableStatus.PREPARING
        elif any(o.status == OrderStatus.PENDING or o.status == OrderStatus.ACCEPTED for o in active_orders):
            current_table_status = TableStatus.ORDERING
        elif any(o.status == OrderStatus.SERVED for o in active_orders):
            current_table_status = TableStatus.OCCUPIED

        result.append({
            "id": t.id,
            "table_number": t.table_number,
            "capacity": t.capacity,
            "floor": t.floor,
            "status": current_table_status,
            "has_pending_call": active_call is not None,
            "call_type": active_call.call_type if active_call else None,
            "call_id": active_call.id if active_call else None,
            "active_orders_count": len(active_orders),
            "orders": [
                {
                    "id": o.id,
                    "order_number": o.order_number,
                    "status": o.status,
                    "total_amount": float(o.total_amount),
                    "payment_status": o.payment_status
                } for o in active_orders
            ]
        })

    return result

@router.get("/calls", response_model=List[WaiterCallResponse])
def get_waiter_calls(
    current_user: User = Depends(require_waiter),
    db: Session = Depends(get_db)
):
    calls = db.query(WaiterCall).filter(
        WaiterCall.restaurant_id == current_user.restaurant_id,
        WaiterCall.status.in_([WaiterCallStatus.PENDING, WaiterCallStatus.ACKNOWLEDGED])
    ).order_by(WaiterCall.created_at.desc()).all()

    for c in calls:
        if c.table:
            c.table_number = c.table.table_number
    return calls

@router.post("/calls", response_model=WaiterCallResponse)
async def customer_call_waiter(
    payload: WaiterCallCreate,
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == payload.table_token,
        RestaurantTable.is_active == True
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Invalid table token")

    session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()

    call = WaiterCall(
        restaurant_id=table.restaurant_id,
        table_id=table.id,
        session_id=session.id if session else None,
        call_type=payload.call_type,
        status=WaiterCallStatus.PENDING
    )
    db.add(call)
    table.status = TableStatus.NEEDS_ASSISTANCE
    db.commit()
    db.refresh(call)
    call.table_number = table.table_number

    event_name = "bill_requested" if payload.call_type == "bill" else "waiter_called"
    event_data = {
        "call_id": call.id,
        "table_id": table.id,
        "table_number": table.table_number,
        "call_type": call.call_type,
        "status": call.status,
        "created_at": call.created_at.isoformat()
    }
    # Send instant alert to waiters and admins
    await ws_manager.broadcast_to_restaurant(
        restaurant_id=table.restaurant_id,
        event=event_name,
        data=event_data,
        target_roles=["waiter", "restaurant_admin"]
    )

    return call

@router.put("/calls/{call_id}/acknowledge")
async def acknowledge_call(
    call_id: int,
    current_user: User = Depends(require_waiter),
    db: Session = Depends(get_db)
):
    call = db.query(WaiterCall).filter(
        WaiterCall.id == call_id,
        WaiterCall.restaurant_id == current_user.restaurant_id
    ).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call alert not found")

    call.status = WaiterCallStatus.ACKNOWLEDGED
    db.commit()

    return {"message": "Call acknowledged", "call_id": call.id, "status": call.status}

@router.put("/calls/{call_id}/complete")
async def complete_call(
    call_id: int,
    current_user: User = Depends(require_waiter),
    db: Session = Depends(get_db)
):
    call = db.query(WaiterCall).filter(
        WaiterCall.id == call_id,
        WaiterCall.restaurant_id == current_user.restaurant_id
    ).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call alert not found")

    call.status = WaiterCallStatus.COMPLETED
    call.resolved_at = datetime.datetime.utcnow()
    call.resolved_by_user_id = current_user.id
    
    # Check if there are other pending calls on this table
    other_calls = db.query(WaiterCall).filter(
        WaiterCall.table_id == call.table_id,
        WaiterCall.id != call.id,
        WaiterCall.status.in_([WaiterCallStatus.PENDING, WaiterCallStatus.ACKNOWLEDGED])
    ).first()

    if not other_calls and call.table:
        call.table.status = TableStatus.OCCUPIED

    db.commit()

    return {"message": "Assistance call resolved successfully", "call_id": call.id, "status": call.status}

@router.post("/orders/{order_id}/serve")
async def mark_food_served(
    order_id: int,
    current_user: User = Depends(require_waiter),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == current_user.restaurant_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = OrderStatus.SERVED
    for it in order.items:
        it.status = "served"

    if order.table:
        order.table.status = TableStatus.OCCUPIED

    history = OrderStatusHistory(
        order_id=order.id,
        previous_status=old_status,
        new_status=OrderStatus.SERVED,
        changed_by_user_id=current_user.id,
        notes=f"Order served to table by Waiter ({current_user.full_name})."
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
    await ws_manager.broadcast_to_restaurant(order.restaurant_id, "order_served", event_data)
    await ws_manager.broadcast_to_order(order.id, "order_served", event_data)
    if order.table_id:
        await ws_manager.broadcast_to_table(order.table_id, "order_served", event_data)

    return {"message": "Food marked as served", "order_id": order.id}

@router.post("/tables/{table_id}/reset")
async def reset_table_cleaned(
    table_id: int,
    current_user: User = Depends(require_waiter),
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == table_id,
        RestaurantTable.restaurant_id == current_user.restaurant_id
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    table.status = TableStatus.AVAILABLE

    # Close active session if any
    active_session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()
    if active_session:
        active_session.status = "closed"
        active_session.closed_at = datetime.datetime.utcnow()

    db.commit()
    return {"message": f"Table {table.table_number} marked clean and available", "status": table.status}
