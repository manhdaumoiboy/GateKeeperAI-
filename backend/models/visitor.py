import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.models.base import Base


class Visitor(Base):
    __tablename__ = "visitors"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    resident_id = Column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    apartment_code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    visitor_type = Column(String(50), nullable=False) # 'shipper', 'guest', etc.
    phone = Column(String(20), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    resident = relationship("User", back_populates="visitors")
    passes = relationship("Passes", back_populates="visitor", cascade="all, delete-orphan")
