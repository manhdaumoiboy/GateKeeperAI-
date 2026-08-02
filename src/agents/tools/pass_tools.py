"""CRUD pass operations cho GateKeeper Agent.

Cung cấp: create_visitor_pass, list_active_passes, update_pass_tool, revoke_pass.
Mọi hàm nhận Session + resident_id, tự kiểm tra ownership.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import and_
from sqlalchemy.orm import Session

from src.agents.tools.apartment_tools import get_resident_apartments
from src.models.tables import Pass, Visitor
from src.services.token_generator import generate_otp, generate_qr_token

# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------


@dataclass
class CreatePassResult:
    """Kết quả tạo pass mới."""

    pass_data: dict | None  # PassInfo-like dict
    qr_token: str | None  # raw token (chỉ trả 1 lần)
    otp_code: str | None  # raw OTP (chỉ trả 1 lần)
    used_defaults: dict | None
    error: str | None = None


@dataclass
class UpdatePassResult:
    """Kết quả cập nhật pass."""

    pass_data: dict | None
    changes: dict | None  # {"field": {"before": old, "after": new}}
    error: str | None = None


@dataclass
class RevokePassResult:
    """Kết quả thu hồi pass."""

    success: bool
    already_revoked: bool = False
    error: str | None = None


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _pass_to_dict(pass_obj: Pass) -> dict:
    """Chuyển Pass ORM object thành dict dạng PassInfo (không chứa hash)."""
    return {
        "pass_id": pass_obj.id,
        "visitor_name": pass_obj.visitor.name,
        "visitor_type": pass_obj.visitor.visitor_type,
        "apartment_code": pass_obj.visitor.apartment_code,
        "valid_from": pass_obj.valid_from,
        "valid_until": pass_obj.valid_until,
        "max_uses": pass_obj.max_uses,
        "use_count": pass_obj.use_count,
        "status": pass_obj.status,
    }


# ---------------------------------------------------------------------------
# 1. create_visitor_pass
# ---------------------------------------------------------------------------


def create_visitor_pass(
    db: Session,
    resident_id: str,
    visitor_name: str,
    visitor_type: str,
    apartment_code: str,
    valid_until: datetime,
    max_uses: int = 1,
    visitor_phone: str | None = None,
    note: str | None = None,
) -> CreatePassResult:
    """Tạo visitor + pass trong một transaction.

    - Verify apartment_code belongs to resident via family_members
    - Generate token + OTP, store hashes
    - OTP collision check: regenerate max 5 times if hash collides with active pass
      in same apartment
    - Rollback on any failure

    Requirements: 6.1, 6.2, 6.3, 6.4, 6.7, 6.8
    """
    try:
        # --- Verify apartment ownership ---
        apartments = get_resident_apartments(db, resident_id)
        if apartment_code not in apartments:
            return CreatePassResult(
                pass_data=None,
                qr_token=None,
                otp_code=None,
                used_defaults=None,
                error="apartment_not_owned",
            )

        # --- Generate QR token ---
        raw_token, token_hash = generate_qr_token()

        # --- Generate OTP with collision check ---
        max_otp_retries = 5
        raw_otp: str | None = None
        otp_hash: str | None = None

        for _ in range(max_otp_retries):
            candidate_otp, candidate_hash = generate_otp()
            # Check collision: same otp_hash on active pass in same apartment
            collision = (
                db.query(Pass.id)
                .join(Visitor, Pass.visitor_id == Visitor.id)
                .filter(
                    and_(
                        Visitor.apartment_code == apartment_code,
                        Pass.otp_hash == candidate_hash,
                        Pass.status == "active",
                        Pass.valid_until >= datetime.now(UTC),
                    )
                )
                .first()
            )
            if collision is None:
                raw_otp = candidate_otp
                otp_hash = candidate_hash
                break

        if raw_otp is None or otp_hash is None:
            return CreatePassResult(
                pass_data=None,
                qr_token=None,
                otp_code=None,
                used_defaults=None,
                error="otp_collision_exceeded",
            )

        # --- Determine defaults used ---
        now = datetime.now(UTC)
        used_defaults: dict = {}
        if max_uses == 1:
            used_defaults["max_uses"] = 1

        # --- Create Visitor ---
        visitor = Visitor(
            resident_id=resident_id,
            apartment_code=apartment_code,
            name=visitor_name,
            visitor_type=visitor_type,
            phone=visitor_phone,
            note=note,
        )
        db.add(visitor)
        db.flush()  # get visitor.id

        # --- Create Pass ---
        pass_obj = Pass(
            visitor_id=visitor.id,
            token_hash=token_hash,
            otp_hash=otp_hash,
            status="active",
            valid_from=now,
            valid_until=valid_until,
            max_uses=max_uses,
            use_count=0,
            created_by_agent=True,
        )
        db.add(pass_obj)
        db.flush()  # get pass_obj.id

        db.commit()
        db.refresh(pass_obj)
        db.refresh(visitor)

        return CreatePassResult(
            pass_data=_pass_to_dict(pass_obj),
            qr_token=raw_token,
            otp_code=raw_otp,
            used_defaults=used_defaults if used_defaults else None,
            error=None,
        )

    except Exception as exc:
        db.rollback()
        return CreatePassResult(
            pass_data=None,
            qr_token=None,
            otp_code=None,
            used_defaults=None,
            error=f"db_write_failed: {exc}",
        )


# ---------------------------------------------------------------------------
# 2. list_active_passes
# ---------------------------------------------------------------------------


def list_active_passes(
    db: Session,
    resident_id: str,
    visitor_name_filter: str | None = None,
    apartment_filter: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """Lấy pass đang active của cư dân.

    JOIN visitors ON passes.visitor_id = visitors.id
    WHERE visitors.resident_id = resident_id
      AND passes.status = 'active'
      AND passes.valid_until >= now()
      AND passes.use_count < passes.max_uses
    ORDER BY passes.valid_until ASC
    LIMIT limit

    Không trả token_hash, otp_hash.

    Requirements: 9.1, 9.3, 9.5, 9.6
    """
    now = datetime.now(UTC)

    query = (
        db.query(Pass)
        .join(Visitor, Pass.visitor_id == Visitor.id)
        .filter(
            and_(
                Visitor.resident_id == resident_id,
                Pass.status == "active",
                Pass.valid_until >= now,
                Pass.use_count < Pass.max_uses,
            )
        )
    )

    if visitor_name_filter:
        query = query.filter(Visitor.name.ilike(f"%{visitor_name_filter}%"))

    if apartment_filter:
        query = query.filter(Visitor.apartment_code == apartment_filter)

    query = query.order_by(Pass.valid_until.asc()).limit(limit)

    results = query.all()
    return [_pass_to_dict(p) for p in results]


# ---------------------------------------------------------------------------
# 3. update_pass_tool
# ---------------------------------------------------------------------------


def update_pass_tool(
    db: Session,
    resident_id: str,
    pass_id: str,
    updates: dict,
) -> UpdatePassResult:
    """Cập nhật pass, kiểm tra quyền sở hữu.

    - Check ownership: pass.visitor.resident_id == resident_id
    - Validate max_uses >= use_count
    - Apply updates (valid_until, max_uses)
    - Return before/after changes

    Requirements: 7.5, 7.7, 10.3, 10.4
    """
    pass_obj = (
        db.query(Pass)
        .join(Visitor, Pass.visitor_id == Visitor.id)
        .filter(Pass.id == pass_id)
        .first()
    )

    if pass_obj is None:
        return UpdatePassResult(
            pass_data=None,
            changes=None,
            error="pass_not_owned",
        )

    # Check ownership
    if pass_obj.visitor.resident_id != resident_id:
        return UpdatePassResult(
            pass_data=None,
            changes=None,
            error="pass_not_owned",
        )

    # Validate max_uses if being updated
    new_max_uses = updates.get("max_uses")
    if new_max_uses is not None and new_max_uses < pass_obj.use_count:
        return UpdatePassResult(
            pass_data=None,
            changes=None,
            error="max_uses_below_use_count",
        )

    # Apply updates and track changes
    changes: dict = {}
    allowed_fields = {"valid_until", "max_uses"}

    for field in allowed_fields:
        if field in updates:
            old_value = getattr(pass_obj, field)
            new_value = updates[field]
            if old_value != new_value:
                changes[field] = {"before": old_value, "after": new_value}
                setattr(pass_obj, field, new_value)

    db.commit()
    db.refresh(pass_obj)

    return UpdatePassResult(
        pass_data=_pass_to_dict(pass_obj),
        changes=changes if changes else None,
        error=None,
    )


# ---------------------------------------------------------------------------
# 4. revoke_pass
# ---------------------------------------------------------------------------


def revoke_pass(
    db: Session,
    resident_id: str,
    pass_id: str,
) -> RevokePassResult:
    """Thu hồi pass (status → 'revoked').

    - Check ownership
    - Idempotent: already revoked → success + already_revoked=True

    Requirements: 8.2, 8.4, 10.3, 10.4
    """
    pass_obj = (
        db.query(Pass)
        .join(Visitor, Pass.visitor_id == Visitor.id)
        .filter(Pass.id == pass_id)
        .first()
    )

    if pass_obj is None:
        return RevokePassResult(success=False, error="pass_not_owned")

    # Check ownership
    if pass_obj.visitor.resident_id != resident_id:
        return RevokePassResult(success=False, error="pass_not_owned")

    # Idempotent: already revoked
    if pass_obj.status == "revoked":
        return RevokePassResult(success=True, already_revoked=True)

    # Revoke
    pass_obj.status = "revoked"
    db.commit()

    return RevokePassResult(success=True, already_revoked=False)
