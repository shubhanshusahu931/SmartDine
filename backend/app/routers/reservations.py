import datetime
import random
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.table import RestaurantTable, TableReservation, TableReservationStatus, TableStatus
from app.schemas.table import ReservationCreate, ReservationResponse, ReservationStatusUpdate
from app.dependencies.auth import require_staff
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/reservations", tags=["Table Reservations"])

@router.post("", response_model=ReservationResponse)
async def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db)):
    """
    Public online table booking endpoint for restaurant customers.
    """
    # 1. Determine restaurant
    target_rest_id = payload.restaurant_id
    if not target_rest_id:
        first_rest = db.query(Restaurant).first()
        target_rest_id = first_rest.id if first_rest else 1

    restaurant = db.query(Restaurant).filter(Restaurant.id == target_rest_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    # 2. Find suitable available table if possible
    assigned_table = None
    table_query = db.query(RestaurantTable).filter(
        RestaurantTable.restaurant_id == target_rest_id,
        RestaurantTable.is_active == True,
        RestaurantTable.capacity >= payload.guests_count,
        RestaurantTable.status == TableStatus.AVAILABLE
    )
    if payload.floor:
        table_query = table_query.filter(RestaurantTable.floor == payload.floor)
    
    assigned_table = table_query.first()
    if not assigned_table:
        # Fallback to any table with enough capacity
        assigned_table = db.query(RestaurantTable).filter(
            RestaurantTable.restaurant_id == target_rest_id,
            RestaurantTable.is_active == True,
            RestaurantTable.capacity >= payload.guests_count
        ).first()

    # 3. Generate unique booking code
    rnd = random.randint(1000, 9999)
    booking_code = f"RES-{rnd}"

    # 4. Create reservation record
    reservation = TableReservation(
        restaurant_id=target_rest_id,
        table_id=assigned_table.id if assigned_table else None,
        booking_code=booking_code,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        customer_email=payload.customer_email,
        guests_count=payload.guests_count,
        reservation_date=payload.reservation_date,
        reservation_time=payload.reservation_time,
        special_requests=payload.special_requests,
        status=TableReservationStatus.CONFIRMED
    )
    db.add(reservation)

    # If table assigned, mark table as RESERVED
    if assigned_table:
        assigned_table.status = TableStatus.RESERVED

    db.commit()
    db.refresh(reservation)

    # Simulated SMS notification to customer
    rest_name = restaurant.name or "SmartDine"
    tbl_str = f"({assigned_table.table_number})" if assigned_table else ""
    sms_msg = (
        f"Namaste {payload.customer_name}! Your table reservation {booking_code} at {rest_name} {tbl_str} "
        f"for {payload.guests_count} guests on {payload.reservation_date} at {payload.reservation_time} is CONFIRMED. "
        f"We look forward to hosting you! 🙏✨"
    )
    print(f"[SMS Gateway] Dispatched Reservation SMS to {payload.customer_phone}: {sms_msg}")

    # WebSocket Broadcast to Waiters and Admin
    await ws_manager.broadcast_to_restaurant(
        target_rest_id,
        "new_reservation",
        {
            "booking_code": booking_code,
            "customer_name": payload.customer_name,
            "guests_count": payload.guests_count,
            "time": f"{payload.reservation_date} {payload.reservation_time}",
            "table_number": assigned_table.table_number if assigned_table else "Unassigned"
        }
    )

    return {
        "id": reservation.id,
        "restaurant_id": reservation.restaurant_id,
        "table_id": reservation.table_id,
        "table_number": assigned_table.table_number if assigned_table else None,
        "booking_code": reservation.booking_code,
        "customer_name": reservation.customer_name,
        "customer_phone": reservation.customer_phone,
        "customer_email": reservation.customer_email,
        "guests_count": reservation.guests_count,
        "reservation_date": reservation.reservation_date,
        "reservation_time": reservation.reservation_time,
        "special_requests": reservation.special_requests,
        "status": reservation.status,
        "created_at": reservation.created_at
    }

@router.get("", response_model=List[ReservationResponse])
def list_reservations(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    """
    List all reservations for restaurant staff (Admin & Waiters).
    """
    reservations = db.query(TableReservation).filter(
        TableReservation.restaurant_id == current_user.restaurant_id
    ).order_by(TableReservation.created_at.desc()).all()

    result = []
    for r in reservations:
        tbl_num = r.table.table_number if r.table else None
        result.append({
            "id": r.id,
            "restaurant_id": r.restaurant_id,
            "table_id": r.table_id,
            "table_number": tbl_num,
            "booking_code": r.booking_code,
            "customer_name": r.customer_name,
            "customer_phone": r.customer_phone,
            "customer_email": r.customer_email,
            "guests_count": r.guests_count,
            "reservation_date": r.reservation_date,
            "reservation_time": r.reservation_time,
            "special_requests": r.special_requests,
            "status": r.status,
            "created_at": r.created_at
        })
    return result

@router.put("/{reservation_id}/status", response_model=ReservationResponse)
async def update_reservation_status(
    reservation_id: int,
    payload: ReservationStatusUpdate,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    """
    Update reservation status (seated, confirmed, cancelled).
    If 'seated', changes table status to OCCUPIED.
    If 'cancelled', frees the table to AVAILABLE.
    """
    reservation = db.query(TableReservation).filter(
        TableReservation.id == reservation_id,
        TableReservation.restaurant_id == current_user.restaurant_id
    ).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")

    reservation.status = payload.status

    if payload.table_id:
        reservation.table_id = payload.table_id

    # Handle table status updates linked to reservation lifecycle
    if reservation.table:
        if payload.status == TableReservationStatus.SEATED:
            reservation.table.status = TableStatus.OCCUPIED
        elif payload.status in [TableReservationStatus.CANCELLED, TableReservationStatus.COMPLETED]:
            reservation.table.status = TableStatus.AVAILABLE

    db.commit()
    db.refresh(reservation)

    return {
        "id": reservation.id,
        "restaurant_id": reservation.restaurant_id,
        "table_id": reservation.table_id,
        "table_number": reservation.table.table_number if reservation.table else None,
        "booking_code": reservation.booking_code,
        "customer_name": reservation.customer_name,
        "customer_phone": reservation.customer_phone,
        "customer_email": reservation.customer_email,
        "guests_count": reservation.guests_count,
        "reservation_date": reservation.reservation_date,
        "reservation_time": reservation.reservation_time,
        "special_requests": reservation.special_requests,
        "status": reservation.status,
        "created_at": reservation.created_at
    }
