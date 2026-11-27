from typing import Optional, List, Dict, Any
from decimal import Decimal
from pydantic import BaseModel

class DashboardOverviewResponse(BaseModel):
    total_revenue: Decimal
    today_revenue: Decimal
    today_orders: int
    active_orders: int
    average_order_value: Decimal
    table_occupancy_rate: float
    popular_dishes_count: int
    low_stock_items_count: int

class DishStat(BaseModel):
    item_id: int
    item_name: str
    total_quantity: int
    total_sales: Decimal

class CategoryStat(BaseModel):
    category_id: int
    category_name: str
    total_items_sold: int
    total_sales: Decimal

class SalesHistoryPoint(BaseModel):
    date: str
    orders_count: int
    revenue: Decimal

class PeakHourStat(BaseModel):
    hour: str
    orders_count: int

class AnalyticsFullResponse(BaseModel):
    overview: DashboardOverviewResponse
    sales_trend: List[SalesHistoryPoint]
    category_breakdown: List[CategoryStat]
    top_dishes: List[DishStat]
    peak_hours: List[PeakHourStat]
    payment_methods: Dict[str, int]
