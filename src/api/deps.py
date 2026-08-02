"""Auth dependency — stub cho development, đọc từ headers.

Production sẽ thay bằng JWT/session verification thật.

Requirements: 10.1, 10.6, 10.7, 14.3
"""

from dataclasses import dataclass

from fastapi import HTTPException, Request


@dataclass
class SessionContext:
    """Thông tin session của cư dân đã xác thực."""

    resident_id: str
    role: str
    full_name: str


async def get_current_resident(request: Request) -> SessionContext:
    """STUB auth dependency — reads from headers for dev.

    Headers: X-Resident-Id, X-Role, X-Full-Name
    - Missing resident_id → 401
    - role != "resident" → 403
    """
    resident_id = request.headers.get("X-Resident-Id")
    if not resident_id:
        raise HTTPException(status_code=401, detail="unauthorized")
    role = request.headers.get("X-Role", "resident")
    if role != "resident":
        raise HTTPException(status_code=403, detail="forbidden")
    full_name = request.headers.get("X-Full-Name", "Cư dân")
    return SessionContext(resident_id=resident_id, role=role, full_name=full_name)
