from enum import Enum

from pydantic import BaseModel, EmailStr, Field


class UserRole(str, Enum):
    admin = "admin"
    member = "member"
    viewer = "viewer"


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: UserRole
    is_active: bool
    mfa_enabled: bool = False
    active_tenant_id: str | None = None
    api_key_scopes: list[str] | None = Field(default=None, exclude=True)
    tenant_id: str | None = Field(default=None, exclude=True)
    tenant_role: str | None = Field(default=None, exclude=True)
    session_id: str | None = Field(default=None, exclude=True)
    api_key_tenant_id: str | None = Field(default=None, exclude=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
