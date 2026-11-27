from decimal import Decimal
import logging
from sqlalchemy.orm import Session
from app.models.order import Order
from app.models.inventory import InventoryItem, Recipe, InventoryTransaction

logger = logging.getLogger("smartdine.inventory")

def deduct_inventory_for_order(order: Order, db: Session):
    """
    Deducts raw materials from inventory based on order items and recipes.
    Records inventory transactions and prevents negative stock crash while warning.
    Guarantees idempotency so inventory is not deducted multiple times.
    """
    existing_tx = db.query(InventoryTransaction).filter(
        InventoryTransaction.reference_id == order.order_number,
        InventoryTransaction.transaction_type == "order_consumption"
    ).first()
    if existing_tx:
        return

    for order_item in order.items:
        if not order_item.menu_item_id:
            continue
        
        recipes = db.query(Recipe).filter(Recipe.menu_item_id == order_item.menu_item_id).all()
        for recipe in recipes:
            inv_item = db.query(InventoryItem).filter(InventoryItem.id == recipe.inventory_item_id).first()
            if not inv_item:
                continue
            
            consumed_qty = Decimal(order_item.quantity) * Decimal(recipe.quantity_required)
            inv_item.current_stock = Decimal(inv_item.current_stock) - consumed_qty
            
            # Log transaction
            tx = InventoryTransaction(
                inventory_item_id=inv_item.id,
                transaction_type="order_consumption",
                quantity=-consumed_qty,
                reference_id=order.order_number,
                notes=f"Auto-deducted for order {order.order_number} ({order_item.item_name} x{order_item.quantity})"
            )
            db.add(tx)
            
            if inv_item.current_stock <= inv_item.minimum_stock:
                logger.warning(f"Low stock alert: {inv_item.name} has only {inv_item.current_stock} {inv_item.unit} remaining!")
    
    db.commit()
