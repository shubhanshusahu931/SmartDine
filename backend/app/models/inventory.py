import datetime
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False, index=True)
    sku = Column(String(50), nullable=True)
    current_stock = Column(Numeric(10, 2), default=0.00, nullable=False)
    minimum_stock = Column(Numeric(10, 2), default=5.00, nullable=False)
    unit = Column(String(20), default="pcs")  # kg, g, l, ml, pcs
    cost_per_unit = Column(Numeric(10, 2), default=0.00)
    last_restocked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    restaurant = relationship("Restaurant", back_populates="inventory_items")
    recipes = relationship("Recipe", back_populates="inventory_item", cascade="all, delete-orphan")
    transactions = relationship("InventoryTransaction", back_populates="inventory_item", cascade="all, delete-orphan")


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False, index=True)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity_required = Column(Numeric(10, 3), default=1.000, nullable=False)

    menu_item = relationship("MenuItem", back_populates="recipes")
    inventory_item = relationship("InventoryItem", back_populates="recipes")


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_type = Column(String(30), nullable=False)  # in, out, waste, adjustment, order_consumption
    quantity = Column(Numeric(10, 3), nullable=False)  # positive for addition, negative for deduction
    reference_id = Column(String(64), nullable=True)  # e.g. order_number or PO number
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    inventory_item = relationship("InventoryItem", back_populates="transactions")
