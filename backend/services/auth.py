from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.models.user import User
from backend.schemas.auth import UserCreate
from backend.core.security import get_password_hash, verify_password
from backend.core.exceptions import AppException
from backend.core.enums import ErrorCode


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def register_user(db: Session, user_in: UserCreate) -> User:
    # Check if user already exists
    existing_user = get_user_by_email(db, email=user_in.email)
    if existing_user:
        raise AppException(
            error_code=ErrorCode.VALIDATION_ERROR,
            message="Email đã được đăng ký",
            status_code=400
        )

    # Create new user
    db_user = User(
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        role=user_in.role,
        # apartment_code=user_in.apartment_code,
        phone=user_in.phone
    )
    
    try:
        db.add(db_user)
        db.flush()
        db.refresh(db_user)
        db.commit()
    except Exception as e:
        db.rollback()
        if isinstance(e, IntegrityError):
            raise AppException(
                error_code=ErrorCode.VALIDATION_ERROR,
                message="Không thể tạo người dùng. Dữ liệu không hợp lệ.",
                status_code=400
            )
        raise e
        
    return db_user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = get_user_by_email(db, email=email)
    if not user:
        raise AppException(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Email hoặc mật khẩu không chính xác",
            status_code=401
        )
    if not verify_password(password, user.password_hash):
        raise AppException(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Email hoặc mật khẩu không chính xác",
            status_code=401
        )
    return user
