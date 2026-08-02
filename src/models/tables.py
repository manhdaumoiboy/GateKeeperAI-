"""ORM models (SQLAlchemy) cho GateKeeper AI.

6 bảng: users, families, family_members, visitors, passes, access_logs.
Khớp với docs/database-schema.md.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    memberships: Mapped[list[FamilyMember]] = relationship(back_populates="user")
    visitors: Mapped[list[Visitor]] = relationship(back_populates="resident")

    __table_args__ = (
        CheckConstraint("role IN ('resident','security')", name="ck_users_role"),
    )


class Family(Base):
    __tablename__ = "families"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    apartment_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    members: Mapped[list[FamilyMember]] = relationship(back_populates="family")


class FamilyMember(Base):
    __tablename__ = "family_members"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    family_id: Mapped[str] = mapped_column(ForeignKey("families.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    family: Mapped[Family] = relationship(back_populates="members")
    user: Mapped[User] = relationship(back_populates="memberships")

    __table_args__ = (
        UniqueConstraint("family_id", "user_id", name="uq_family_member"),
    )


class Visitor(Base):
    __tablename__ = "visitors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resident_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    apartment_code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    visitor_type: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    resident: Mapped[User] = relationship(back_populates="visitors")
    passes: Mapped[list[Pass]] = relationship(back_populates="visitor")


class Pass(Base):
    __tablename__ = "passes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    visitor_id: Mapped[str] = mapped_column(ForeignKey("visitors.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False, index=True)
    # OTP dự phòng khi khách không hiện được QR (hết pin / không có mạng).
    # Bảo an nhập mã căn hộ + OTP. Cùng trỏ về pass này nên ăn chung
    # use_count / valid_until với QR — không lách được giới hạn.
    otp_hash: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    otp_failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    otp_locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    max_uses: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    use_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_by_agent: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    visitor: Mapped[Visitor] = relationship(back_populates="passes")
    logs: Mapped[list[AccessLog]] = relationship(back_populates="pass_")

    __table_args__ = (
        CheckConstraint("status IN ('active','used','revoked')", name="ck_passes_status"),
    )


class AccessLog(Base):
    __tablename__ = "access_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    pass_id: Mapped[str | None] = mapped_column(ForeignKey("passes.id"), nullable=True, index=True)
    security_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    scanned_token: Mapped[str] = mapped_column(Text, nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False, default="qr")
    result: Mapped[str] = mapped_column(String(20), nullable=False)
    deny_reason: Mapped[str | None] = mapped_column(String(50), nullable=True)
    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    pass_: Mapped[Pass | None] = relationship(back_populates="logs")

    __table_args__ = (
        CheckConstraint("result IN ('granted','denied')", name="ck_logs_result"),
        CheckConstraint("method IN ('qr','otp')", name="ck_logs_method"),
    )
