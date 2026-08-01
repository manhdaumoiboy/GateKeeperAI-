from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.enums import ErrorCode, Role
from backend.core.exceptions import AppException
from backend.core.security import decode_access_token
from backend.models.user import User

# Define the OAuth2 scheme. The tokenUrl is the endpoint where clients can get a token.
# Adjust the URL to match your actual login endpoint if different.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> dict:
    """
    Dependency to get the current authenticated user from the JWT token.
    Raises UNAUTHORIZED if token is missing, invalid, or expired, or if user no longer exists.
    """
    payload = decode_access_token(token)
    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise AppException(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Không thể xác thực danh tính",
            status_code=401
        )
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppException(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Người dùng không tồn tại hoặc đã bị xóa",
            status_code=401
        )
        
    return payload


async def get_current_resident(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Dependency to get the current user and ensure they are a resident.
    Raises FORBIDDEN if the user is not a resident.
    """
    role = current_user.get("role")
    if role != Role.RESIDENT:
        raise AppException(
            error_code=ErrorCode.FORBIDDEN,
            message="Bạn không có quyền truy cập tài nguyên này (yêu cầu quyền Cư dân)",
            status_code=403
        )
    return current_user


async def get_current_security(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Dependency to get the current user and ensure they are a security guard.
    Raises FORBIDDEN if the user is not a security guard.
    """
    role = current_user.get("role")
    if role != Role.SECURITY:
        raise AppException(
            error_code=ErrorCode.FORBIDDEN,
            message="Bạn không có quyền truy cập tài nguyên này (yêu cầu quyền Bảo an)",
            status_code=403
        )
    return current_user
