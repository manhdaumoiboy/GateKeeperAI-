import uuid

from sqlalchemy import CheckConstraint, Column, DateTime, String, func
from sqlalchemy.orm import relationship

from backend.models.base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('resident', 'security')", name='ck_users_role'),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String(20), nullable=False) # 'resident' or 'security'
    # apartment_code = Column(String, nullable=True) # for resident
    phone = Column(String(20), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visitors = relationship("Visitor", back_populates="resident", cascade="all, delete-orphan")
    access_logs_checked = relationship("AccessLog", back_populates="security_guard", cascade="all, delete-orphan")
    family_memberships = relationship("FamilyMember", back_populates="user", cascade="all, delete-orphan")
