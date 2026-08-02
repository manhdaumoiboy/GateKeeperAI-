from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from backend.core.config import settings
from backend.core.enums import ErrorCode
from backend.core.exceptions import AppException

pwd_context = PasswordHash((BcryptHasher(),))


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # bcrypt limits passwords to 72 bytes
    return pwd_context.verify(plain_password[:72], hashed_password)


def get_password_hash(password: str) -> str:
    # bcrypt limits passwords to 72 bytes
    return pwd_context.hash(password[:72])


def create_access_token(
    subject: str | Any, expires_delta: timedelta | None = None, claims: dict[str, Any] | None = None
) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode = {"sub": str(subject), "exp": expire}
    if claims:
        to_encode.update(claims)
        
    encoded_jwt = jwt.encode(
        to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        decoded_token = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        return decoded_token
    except jwt.ExpiredSignatureError:
        raise AppException(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Token đã hết hạn",
            status_code=401
        )
    except jwt.InvalidTokenError:
        raise AppException(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Token không hợp lệ",
            status_code=401
        )
