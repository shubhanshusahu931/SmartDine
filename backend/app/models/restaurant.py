import datetime
from sqlalchemy import Column, Integer, String, Text, Numeric, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), nullable=False, index=True)
    slug = Column(String(150), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    phone = Column(String(30), nullable=True)
    email = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    logo_url = Column(String(255), nullable=True)
    currency = Column(String(10), default="INR")
    currency_symbol = Column(String(10), default="₹")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    settings = relationship("RestaurantSettings", back_populates="restaurant", uselist=False, cascade="all, delete-orphan")
    users = relationship("User", back_populates="restaurant", cascade="all, delete-orphan")
    tables = relationship("RestaurantTable", back_populates="restaurant", cascade="all, delete-orphan")
    categories = relationship("MenuCategory", back_populates="restaurant", cascade="all, delete-orphan")
    menu_items = relationship("MenuItem", back_populates="restaurant", cascade="all, delete-orphan")
    addons = relationship("FoodAddon", back_populates="restaurant", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="restaurant", cascade="all, delete-orphan")
    waiter_calls = relationship("WaiterCall", back_populates="restaurant", cascade="all, delete-orphan")
    coupons = relationship("Coupon", back_populates="restaurant", cascade="all, delete-orphan")
    inventory_items = relationship("InventoryItem", back_populates="restaurant", cascade="all, delete-orphan")


class RestaurantSettings(Base):
    __tablename__ = "restaurant_settings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), unique=True, nullable=False)
    gst_percentage = Column(Numeric(5, 2), default=5.00)  # e.g., 5.00%
    service_charge_percentage = Column(Numeric(5, 2), default=2.50)  # e.g., 2.50%
    enable_coupons = Column(Boolean, default=True)
    allow_table_ordering = Column(Boolean, default=True)
    opening_time = Column(String(10), default="09:00 AM")
    closing_time = Column(String(10), default="11:00 PM")
    auto_deduct_inventory = Column(Boolean, default=True)
    currency_symbol = Column(String(10), default="₹")
    contact_phone = Column(String(30), nullable=True)
    contact_email = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)

    restaurant = relationship("Restaurant", back_populates="settings")
