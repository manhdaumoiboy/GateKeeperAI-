import uuid

from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID

from backend.models.base import Base


class Visitor(Base):
    __tablename__ = "visitors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resident_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    apartment_code = Column(String, nullable=True)
    name = Column(String, nullable=False)
    visitor_type = Column(String, nullable=True) # 'shipper', 'guest', etc.
    phone = Column(String, nullable=True)
