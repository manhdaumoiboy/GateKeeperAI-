from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import create_access_token
from backend.api.dependencies import get_current_user
from backend.models.user import User
from backend.schemas.auth import UserCreate, UserLogin, TokenResponse, UserResponse
from backend.services.auth import register_user, authenticate_user
from backend.core.responses import SuccessResponse, success_response

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[TokenResponse]
)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    user = register_user(db, user_in=user_in)
    access_token = create_access_token(subject=user.id)
    token_response = TokenResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        token_type="bearer"
    )
    return success_response(data=token_response.model_dump())


@router.post(
    "/login",
    response_model=SuccessResponse[TokenResponse]
)
def login(user_in: UserLogin, db: Session = Depends(get_db)):
    user = authenticate_user(db, email=user_in.email, password=user_in.password)
    access_token = create_access_token(subject=user.id)
    token_response = TokenResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        token_type="bearer"
    )
    return success_response(data=token_response.model_dump())


@router.get(
    "/me",
    response_model=SuccessResponse[UserResponse]
)
def get_me(current_user: User = Depends(get_current_user)):
    user_response = UserResponse.model_validate(current_user)
    return success_response(data=user_response.model_dump())
