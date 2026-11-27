import os
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.table import RestaurantTable, TableSession, TableStatus
from app.models.restaurant import Restaurant, RestaurantSettings
from app.services.qr_service import generate_qr_code_image

router = APIRouter(prefix="/api/qr", tags=["QR Validation"])


@router.get("/tables")
def list_public_qr_tables(db: Session = Depends(get_db)):
    """Public list of active tables and their current QR tokens for homepage & QR selector."""
    tables = (
        db.query(RestaurantTable)
        .filter(RestaurantTable.is_active == True)
        .order_by(RestaurantTable.id)
        .all()
    )
    return [
        {
            "id": t.id,
            "table_number": t.table_number,
            "floor": t.floor,
            "capacity": t.capacity,
            "status": t.status,
            "qr_code_token": t.qr_code_token,
            "qr_image_path": f"/api/qr/image/{t.id}",
        }
        for t in tables
    ]


@router.get("/image/{table_id}")
def get_or_generate_qr_image(table_id: int, request: Request, db: Session = Depends(get_db)):
    """Returns the QR PNG for a table, generating it on-demand if missing on disk."""
    table = db.query(RestaurantTable).filter(RestaurantTable.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    filename = f"table_{table.id}_{table.qr_code_token[:10]}.png"
    file_path = os.path.join(settings.QR_DIR, filename)

    if not os.path.exists(file_path):
        forwarded_host = request.headers.get("x-forwarded-host") or request.headers.get("host")
        forwarded_proto = request.headers.get("x-forwarded-proto") or request.url.scheme
        base_url = f"{forwarded_proto}://{forwarded_host}" if forwarded_host else str(request.base_url).rstrip("/")
        rel_path = generate_qr_code_image(
            table_id=table.id,
            table_number=table.table_number,
            token=table.qr_code_token,
            base_url=base_url,
        )
        if table.qr_image_path != rel_path:
            table.qr_image_path = rel_path
            db.commit()

    return FileResponse(file_path, media_type="image/png")

@router.get("/validate/{token}")
def validate_qr_token(token: str, db: Session = Depends(get_db)):
    table = db.query(RestaurantTable).filter(
        RestaurantTable.qr_code_token == token,
        RestaurantTable.is_active == True
    ).first()

    if not table:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid QR code. Table not found or token has expired."
        )

    restaurant = db.query(Restaurant).filter(Restaurant.id == table.restaurant_id).first()
    if not restaurant or not restaurant.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Restaurant is currently inactive or closed."
        )

    rest_settings = db.query(RestaurantSettings).filter(RestaurantSettings.restaurant_id == restaurant.id).first()

    # Look for active session or create new
    session = db.query(TableSession).filter(
        TableSession.table_id == table.id,
        TableSession.status == "active"
    ).first()

    if not session:
        session = TableSession(
            restaurant_id=restaurant.id,
            table_id=table.id,
            status="active"
        )
        db.add(session)
        # Update table status to occupied if it was available
        if table.status == TableStatus.AVAILABLE:
            table.status = TableStatus.OCCUPIED
        db.commit()
        db.refresh(session)

    return {
        "valid": True,
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "slug": restaurant.slug,
            "currency": restaurant.currency,
            "currency_symbol": restaurant.currency_symbol or "₹",
            "logo_url": restaurant.logo_url,
            "address": restaurant.address,
            "phone": restaurant.phone,
        },
        "table": {
            "id": table.id,
            "table_number": table.table_number,
            "capacity": table.capacity,
            "floor": table.floor,
            "status": table.status,
        },
        "session": {
            "session_token": session.session_token,
            "started_at": session.started_at,
        },
        "settings": {
            "gst_percentage": float(rest_settings.gst_percentage) if rest_settings else 5.0,
            "service_charge_percentage": float(rest_settings.service_charge_percentage) if rest_settings else 2.5,
            "allow_table_ordering": rest_settings.allow_table_ordering if rest_settings else True,
            "enable_coupons": rest_settings.enable_coupons if rest_settings else True,
            "opening_time": rest_settings.opening_time if rest_settings else "09:00 AM",
            "closing_time": rest_settings.closing_time if rest_settings else "11:00 PM"
        }
    }
