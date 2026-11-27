from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.models.order import Order, OrderItem, OrderStatus, PaymentStatus
from app.models.table import RestaurantTable, TableStatus
from app.models.billing import Payment
from app.models.menu import MenuItem, MenuCategory
from app.models.inventory import InventoryItem

def get_dashboard_analytics(restaurant_id: int, db: Session) -> dict:
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Total revenue
    total_revenue_query = db.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(
        Order.restaurant_id == restaurant_id,
        Order.payment_status == PaymentStatus.PAID
    ).scalar()
    total_revenue = Decimal(total_revenue_query or 0.00)

    # Today revenue
    today_revenue_query = db.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(
        Order.restaurant_id == restaurant_id,
        Order.payment_status == PaymentStatus.PAID,
        Order.created_at >= today_start
    ).scalar()
    today_revenue = Decimal(today_revenue_query or 0.00)

    # Today's orders count
    today_orders = db.query(func.count(Order.id)).filter(
        Order.restaurant_id == restaurant_id,
        Order.created_at >= today_start
    ).scalar() or 0

    # Active orders count
    active_orders = db.query(func.count(Order.id)).filter(
        Order.restaurant_id == restaurant_id,
        Order.status.in_([OrderStatus.PENDING, OrderStatus.ACCEPTED, OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED])
    ).scalar() or 0

    # Total orders completed/paid for AOV
    paid_orders_count = db.query(func.count(Order.id)).filter(
        Order.restaurant_id == restaurant_id,
        Order.payment_status == PaymentStatus.PAID
    ).scalar() or 0
    
    aov = (total_revenue / Decimal(paid_orders_count)) if paid_orders_count > 0 else Decimal("0.00")

    # Table occupancy rate
    total_tables = db.query(func.count(RestaurantTable.id)).filter(
        RestaurantTable.restaurant_id == restaurant_id,
        RestaurantTable.is_active == True
    ).scalar() or 0

    occupied_tables = db.query(func.count(RestaurantTable.id)).filter(
        RestaurantTable.restaurant_id == restaurant_id,
        RestaurantTable.is_active == True,
        RestaurantTable.status.in_([TableStatus.OCCUPIED, TableStatus.ORDERING, TableStatus.PREPARING, TableStatus.READY, TableStatus.NEEDS_ASSISTANCE])
    ).scalar() or 0

    occupancy_rate = round((occupied_tables / total_tables * 100), 1) if total_tables > 0 else 0.0

    # Low stock items count
    low_stock_count = db.query(func.count(InventoryItem.id)).filter(
        InventoryItem.restaurant_id == restaurant_id,
        InventoryItem.current_stock <= InventoryItem.minimum_stock
    ).scalar() or 0

    # Popular dishes count
    bestseller_count = db.query(func.count(MenuItem.id)).filter(
        MenuItem.restaurant_id == restaurant_id,
        MenuItem.is_bestseller == True
    ).scalar() or 0

    # Sales trend (last 7 days)
    sales_trend = []
    for i in range(6, -1, -1):
        day = (datetime.utcnow() - timedelta(days=i)).date()
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        
        day_rev = db.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(
            Order.restaurant_id == restaurant_id,
            Order.payment_status == PaymentStatus.PAID,
            Order.created_at >= day_start,
            Order.created_at <= day_end
        ).scalar() or 0

        day_count = db.query(func.count(Order.id)).filter(
            Order.restaurant_id == restaurant_id,
            Order.created_at >= day_start,
            Order.created_at <= day_end
        ).scalar() or 0

        sales_trend.append({
            "date": day.strftime("%a, %b %d"),
            "orders_count": day_count,
            "revenue": Decimal(day_rev)
        })

    # Category breakdown
    cat_query = db.query(
        MenuCategory.id,
        MenuCategory.name,
        func.coalesce(func.sum(OrderItem.quantity), 0).label("total_qty"),
        func.coalesce(func.sum(OrderItem.subtotal), 0).label("total_sales")
    ).join(MenuItem, MenuItem.category_id == MenuCategory.id, isouter=True)\
     .join(OrderItem, OrderItem.menu_item_id == MenuItem.id, isouter=True)\
     .filter(MenuCategory.restaurant_id == restaurant_id)\
     .group_by(MenuCategory.id, MenuCategory.name).all()

    category_breakdown = [
        {
            "category_id": c[0],
            "category_name": c[1],
            "total_items_sold": int(c[2]),
            "total_sales": Decimal(c[3])
        } for c in cat_query
    ]

    # Top 5 popular dishes
    top_items_query = db.query(
        OrderItem.menu_item_id,
        OrderItem.item_name,
        func.sum(OrderItem.quantity).label("qty"),
        func.sum(OrderItem.subtotal).label("sales")
    ).join(Order, Order.id == OrderItem.order_id)\
     .filter(Order.restaurant_id == restaurant_id)\
     .group_by(OrderItem.menu_item_id, OrderItem.item_name)\
     .order_by(desc("qty"))\
     .limit(5).all()

    top_dishes = [
        {
            "item_id": t[0] or 0,
            "item_name": t[1],
            "total_quantity": int(t[2]),
            "total_sales": Decimal(t[3])
        } for t in top_items_query
    ]

    # Peak ordering hours
    hour_stats = []
    # 9 AM to 11 PM
    for h in range(9, 24):
        h_str = f"{h:02d}:00"
        # Extract hour from Order.created_at
        h_count = db.query(func.count(Order.id)).filter(
            Order.restaurant_id == restaurant_id,
            func.extract('hour', Order.created_at) == h
        ).scalar() or 0
        hour_stats.append({
            "hour": h_str,
            "orders_count": h_count
        })

    # Payment methods breakdown
    pm_query = db.query(
        Payment.payment_method,
        func.count(Payment.id)
    ).filter(
        Payment.restaurant_id == restaurant_id,
        Payment.payment_status == "completed"
    ).group_by(Payment.payment_method).all()
    
    payment_methods = {pm[0]: pm[1] for pm in pm_query}
    for m in ["cash", "card", "upi", "online"]:
        if m not in payment_methods:
            payment_methods[m] = 0

    return {
        "overview": {
            "total_revenue": total_revenue,
            "today_revenue": today_revenue,
            "today_orders": today_orders,
            "active_orders": active_orders,
            "average_order_value": aov,
            "table_occupancy_rate": occupancy_rate,
            "popular_dishes_count": bestseller_count,
            "low_stock_items_count": low_stock_count
        },
        "sales_trend": sales_trend,
        "category_breakdown": category_breakdown,
        "top_dishes": top_dishes,
        "peak_hours": hour_stats,
        "payment_methods": payment_methods
    }
