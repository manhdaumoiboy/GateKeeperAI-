from uuid import UUID
from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: str # 'resident' or 'security'
    apartment_code: str | None = None
    phone: str | None = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: UUID
    full_name: str
    email: EmailStr
    role: str
    apartment_code: str | None = None
    phone: str | None = None

    model_config = {"from_attributes": True}

class TokenResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = "bearer"
