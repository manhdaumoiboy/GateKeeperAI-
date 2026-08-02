import uuid

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.models.base import Base


class Passes(Base):
    __tablename__ = "passes"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'used', 'revoked')", name='ck_passes_status'),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    visitor_id = Column(String(36), ForeignKey("visitors.id"), nullable=False)
    token_hash = Column(String, unique=True, index=True, nullable=False)
    otp_hash = Column(String, index=True, nullable=False)
    otp_failed_attempts = Column(Integer, nullable=False, default=0)
    otp_locked_until = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="active") # 'active', 'used', 'revoked'
    valid_from = Column(DateTime(timezone=True), nullable=False, default=func.now())
    valid_until = Column(DateTime(timezone=True), nullable=False)
    max_uses = Column(Integer, nullable=False, default=1)
    use_count = Column(Integer, nullable=False, default=0)
    created_by_agent = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visitor = relationship("Visitor", back_populates="passes")
    access_logs = relationship("AccessLog", back_populates="pass_record", cascade="all, delete-orphan")
