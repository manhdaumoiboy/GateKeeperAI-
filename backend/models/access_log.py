import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from backend.models.base import Base


class AccessLog(Base):
    __tablename__ = "access_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pass_id = Column(UUID(as_uuid=True), ForeignKey("passes.id"), nullable=True)
    security_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    scanned_token = Column(String, nullable=True)
    result = Column(String, nullable=False) # 'granted', 'denied'
    deny_reason = Column(String, nullable=True) # 'expire', 'not_found', 'used_up', 'revoked'
    created_at = Column(DateTime(timezone=True), server_default=func.now())
