import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True)
    table_id = Column(Integer, ForeignKey("restaurant_tables.id", ondelete="SET NULL"), nullable=True)
    
    food_rating = Column(Integer, nullable=False, default=5)
    service_rating = Column(Integer, nullable=False, default=5)
    comment = Column(Text, nullable=True)
    customer_name = Column(String(100), default="Guest")
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    order = relationship("Order", back_populates="reviews")
