import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class WaiterCallType:
    WAITER = "waiter"
    WATER = "water"
    CUTLERY = "cutlery"
    BILL = "bill"
    ASSISTANCE = "assistance"

class WaiterCallStatus:
    PENDING = "pending"
    ACKNOWLEDGED = "acknowledged"
    COMPLETED = "completed"

class WaiterCall(Base):
    __tablename__ = "waiter_calls"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    table_id = Column(Integer, ForeignKey("restaurant_tables.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(Integer, ForeignKey("table_sessions.id", ondelete="SET NULL"), nullable=True)
    
    call_type = Column(String(30), default=WaiterCallType.WAITER)
    status = Column(String(30), default=WaiterCallStatus.PENDING, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    resolved_at = Column(DateTime, nullable=True)
    resolved_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    restaurant = relationship("Restaurant", back_populates="waiter_calls")
    table = relationship("RestaurantTable", back_populates="waiter_calls")
    session = relationship("TableSession", back_populates="waiter_calls")
    resolved_by = relationship("User", foreign_keys=[resolved_by_user_id])
