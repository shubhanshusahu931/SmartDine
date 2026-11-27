import datetime
from sqlalchemy import Column, Integer, String, Text, Numeric, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class MenuCategory(Base):
    __tablename__ = "menu_categories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    icon_name = Column(String(50), default="utensils")
    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    restaurant = relationship("Restaurant", back_populates="categories")
    items = relationship("MenuItem", back_populates="category", cascade="all, delete-orphan")


class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("menu_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    description = Column(Text, nullable=True)
    base_price = Column(Numeric(10, 2), nullable=False)
    is_veg = Column(Boolean, default=True)
    is_available = Column(Boolean, default=True)
    is_bestseller = Column(Boolean, default=False)
    image_url = Column(String(255), nullable=True)
    preparation_time_minutes = Column(Integer, default=15)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    restaurant = relationship("Restaurant", back_populates="menu_items")
    category = relationship("MenuCategory", back_populates="items")
    variants = relationship("FoodVariant", back_populates="menu_item", cascade="all, delete-orphan")
    item_addons = relationship("MenuItemAddon", back_populates="menu_item", cascade="all, delete-orphan")
    recipes = relationship("Recipe", back_populates="menu_item", cascade="all, delete-orphan")


class FoodVariant(Base):
    __tablename__ = "food_variants"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)  # e.g., "Regular", "Large", "Full"
    price_adjustment = Column(Numeric(10, 2), default=0.00)  # Amount added/subtracted relative to base_price or absolute variant price
    is_default = Column(Boolean, default=False)

    menu_item = relationship("MenuItem", back_populates="variants")


class FoodAddon(Base):
    __tablename__ = "food_addons"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)  # e.g., "Extra Cheese", "Bacon Bits"
    price = Column(Numeric(10, 2), default=0.00)
    is_available = Column(Boolean, default=True)

    restaurant = relationship("Restaurant", back_populates="addons")
    menu_associations = relationship("MenuItemAddon", back_populates="addon", cascade="all, delete-orphan")


class MenuItemAddon(Base):
    __tablename__ = "menu_item_addons"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False, index=True)
    addon_id = Column(Integer, ForeignKey("food_addons.id", ondelete="CASCADE"), nullable=False, index=True)

    menu_item = relationship("MenuItem", back_populates="item_addons")
    addon = relationship("FoodAddon", back_populates="menu_associations")
