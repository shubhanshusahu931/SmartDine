from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.table import RestaurantTable, TableSession, TableStatus
from app.schemas.table import TableCreate, TableUpdate, TableResponse, CustomerSessionUpdate
from app.services.qr_service import generate_table_token, generate_qr_code_image
from app.dependencies.auth import require_admin, require_staff
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/tables", tags=["Tables & Floor Management"])


def _get_request_base_url(request: Request) -> str:
    forwarded_host = request.headers.get("x-forwarded-host") or request.headers.get("host")
    forwarded_proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    if forwarded_host:
        return f"{forwarded_proto}://{forwarded_host}"
    return str(request.base_url).rstrip("/")


@router.post("", response_model=TableResponse)
def create_table(
    payload: TableCreate,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    token = generate_table_token()
    restaurant = db.query(Restaurant).filter(Restaurant.id == current_user.restaurant_id).first()
    rest_name = restaurant.name if restaurant else "SmartDine"

    # Temporary table object to get an ID or generate after commit
    table = RestaurantTable(
        restaurant_id=current_user.restaurant_id,
        table_number=payload.table_number,
        capacity=payload.capacity,
        floor=payload.floor,
        qr_code_token=token,
        status=TableStatus.AVAILABLE,
        is_active=True
    )
    db.add(table)
    db.commit()
    db.refresh(table)

    # Generate QR image file
    qr_image_path = generate_qr_code_image(
        table_id=table.id,
        table_number=table.table_number,
        token=token,
        restaurant_name=rest_name,
        base_url=_get_request_base_url(request),
    )
    table.qr_image_path = qr_image_path
    db.commit()
    db.refresh(table)

    return table

@router.get("", response_model=List[TableResponse])
def list_tables(
    floor: Optional[str] = None,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    query = db.query(RestaurantTable).filter(
        RestaurantTable.restaurant_id == current_user.restaurant_id,
        RestaurantTable.is_active == True
    )
    if floor:
        query = query.filter(RestaurantTable.floor == floor)
    return query.order_by(RestaurantTable.table_number).all()

@router.get("/{table_id}", response_model=TableResponse)
def get_table(
    table_id: int,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == table_id,
        RestaurantTable.restaurant_id == current_user.restaurant_id
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")
    return table

@router.put("/{table_id}", response_model=TableResponse)
def update_table(
    table_id: int,
    payload: TableUpdate,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == table_id,
        RestaurantTable.restaurant_id == current_user.restaurant_id
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    if payload.table_number is not None:
        table.table_number = payload.table_number
    if payload.capacity is not None:
        table.capacity = payload.capacity
    if payload.floor is not None:
        table.floor = payload.floor
    if payload.status is not None:
        table.status = payload.status
    if payload.is_active is not None:
        table.is_active = payload.is_active

    db.commit()
    db.refresh(table)
    return table

@router.post("/{table_id}/regenerate-qr", response_model=TableResponse)
def regenerate_table_qr(
    table_id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == table_id,
        RestaurantTable.restaurant_id == current_user.restaurant_id
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    new_token = generate_table_token()
    restaurant = db.query(Restaurant).filter(Restaurant.id == current_user.restaurant_id).first()
    rest_name = restaurant.name if restaurant else "SmartDine"

    qr_image_path = generate_qr_code_image(
        table_id=table.id,
        table_number=table.table_number,
        token=new_token,
        restaurant_name=rest_name,
        base_url=_get_request_base_url(request),
    )
    table.qr_code_token = new_token
    table.qr_image_path = qr_image_path
    db.commit()
    db.refresh(table)
    return table

@router.delete("/{table_id}")
def delete_table(
    table_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == table_id,
        RestaurantTable.restaurant_id == current_user.restaurant_id
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    table.is_active = False
    db.commit()
    return {"message": "Table removed successfully"}

class TableStatusPayload(BaseModel):
    status: str

@router.put("/{table_id}/status", response_model=TableResponse)
async def update_table_status(
    table_id: int,
    payload: TableStatusPayload,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == table_id,
        RestaurantTable.restaurant_id == current_user.restaurant_id
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    new_status = payload.status.lower()
    table.status = new_status

    if new_status == TableStatus.AVAILABLE:
        import datetime
        from app.models.order import Order, OrderStatus
        from app.models.waiter import WaiterCall, WaiterCallStatus

        active_session = db.query(TableSession).filter(
            TableSession.table_id == table.id,
            TableSession.status == "active"
        ).first()
        if active_session:
            active_session.status = "closed"
            active_session.closed_at = datetime.datetime.utcnow()

        # Complete any served orders & clear pending calls so floor status stays Available
        db.query(Order).filter(
            Order.table_id == table.id,
            Order.status == OrderStatus.SERVED
        ).update({Order.status: OrderStatus.COMPLETED}, synchronize_session=False)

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
    db.refresh(table)

    await ws_manager.broadcast_to_restaurant(
        current_user.restaurant_id,
        "table_status_updated",
        {"table_id": table.id, "table_number": table.table_number, "status": table.status}
    )

    return table

@router.post("/session-customer/{token}")
def update_table_session_customer(
    token: str,
    payload: CustomerSessionUpdate,
    db: Session = Depends(get_db)
):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == token,
        RestaurantTable.is_active == True
    ).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table token not found")

    session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()

    if not session:
        session = TableSession(
            restaurant_id=table.restaurant_id,
            table_id=table.id,
            status="active"
        )
        db.add(session)

    session.customer_name = payload.customer_name
    session.customer_phone = payload.customer_phone
    session.customer_email = payload.customer_email
    db.commit()
    db.refresh(session)

    return {
        "status": "success",
        "message": f"Welcome, {session.customer_name}!",
        "customer_name": session.customer_name,
        "customer_phone": session.customer_phone,
        "customer_email": session.customer_email
    }
