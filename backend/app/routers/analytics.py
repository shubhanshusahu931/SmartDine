from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsFullResponse
from app.services.analytics_service import get_dashboard_analytics
from app.dependencies.auth import require_admin

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reporting"])

@router.get("", response_model=AnalyticsFullResponse)
def get_analytics(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Returns live aggregated statistics from the database:
    - Overview metrics: Revenue, Orders count, AOV, Table Occupancy Rate, Low stock alerts
    - 7-day revenue & order trends for Chart.js
    - Category sales breakdown
    - Top 5 bestseller dishes
    - Peak ordering hours
    - Payment methods distribution
    """
    return get_dashboard_analytics(
        restaurant_id=current_user.restaurant_id,
        db=db
    )
