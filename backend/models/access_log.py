import uuid

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.models.base import Base


class AccessLog(Base):
    __tablename__ = "access_logs"
    __table_args__ = (
        CheckConstraint("result IN ('granted', 'denied')", name='ck_logs_result'),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    pass_id = Column(String(36), ForeignKey("passes.id"), index=True, nullable=True)
    security_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    scanned_token = Column(String, nullable=False)
    method = Column(String(10), nullable=False, default="qr") # 'qr', 'otp'
    result = Column(String(20), nullable=False) # 'granted', 'denied'
    deny_reason = Column(String(50), nullable=True) # 'expire', 'not_found', 'used_up', 'revoked', 'wrong_otp', 'otp_locked'
    scanned_at = Column(DateTime(timezone=True), server_default=func.now(), index=True, nullable=False)

    pass_record = relationship("Passes", back_populates="access_logs")
    security_guard = relationship("User", back_populates="access_logs_checked")
