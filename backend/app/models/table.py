import datetime
import uuid
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from app.database import Base

class TableStatus:
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    ORDERING = "ordering"
    PREPARING = "preparing"
    READY = "ready"
    NEEDS_ASSISTANCE = "needs_assistance"
    RESERVED = "reserved"

class TableReservationStatus:
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SEATED = "seated"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class RestaurantTable(Base):
    __tablename__ = "restaurant_tables"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    table_number = Column(String(50), nullable=False)
    capacity = Column(Integer, default=4)
    floor = Column(String(50), default="Main Dining Area")
    qr_code_token = Column(String(64), unique=True, index=True, nullable=False)
    qr_image_path = Column(String(255), nullable=True)
    status = Column(String(30), default=TableStatus.AVAILABLE)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    restaurant = relationship("Restaurant", back_populates="tables")
    sessions = relationship("TableSession", back_populates="table", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="table")
    waiter_calls = relationship("WaiterCall", back_populates="table")


class TableSession(Base):
    __tablename__ = "table_sessions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    table_id = Column(Integer, ForeignKey("restaurant_tables.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token = Column(String(64), unique=True, index=True, default=lambda: uuid.uuid4().hex)
    status = Column(String(20), default="active")  # active, closed
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)
    total_amount = Column(Numeric(10, 2), default=0.00)
    paid_amount = Column(Numeric(10, 2), default=0.00)
    customer_name = Column(String(100), nullable=True)
    customer_phone = Column(String(30), nullable=True)
    customer_email = Column(String(100), nullable=True)

    # Relationships
    table = relationship("RestaurantTable", back_populates="sessions")
    orders = relationship("Order", back_populates="session")
    payments = relationship("Payment", back_populates="session")
    waiter_calls = relationship("WaiterCall", back_populates="session")


class TableReservation(Base):
    __tablename__ = "table_reservations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    table_id = Column(Integer, ForeignKey("restaurant_tables.id", ondelete="SET NULL"), nullable=True, index=True)
    booking_code = Column(String(30), unique=True, index=True, nullable=False)
    customer_name = Column(String(100), nullable=False)
    customer_phone = Column(String(30), nullable=False)
    customer_email = Column(String(100), nullable=True)
    guests_count = Column(Integer, default=2)
    reservation_date = Column(String(20), nullable=False)
    reservation_time = Column(String(20), nullable=False)
    special_requests = Column(String(255), nullable=True)
    status = Column(String(30), default=TableReservationStatus.CONFIRMED, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    restaurant = relationship("Restaurant")
    table = relationship("RestaurantTable")
