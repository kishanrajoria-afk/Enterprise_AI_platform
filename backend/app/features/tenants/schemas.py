from pydantic import BaseModel, EmailStr, Field


class TenantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    external_id: str | None = Field(default=None, min_length=1, max_length=255)


class TenantMemberCreate(BaseModel):
    email: EmailStr
    role: str = Field(default="member", pattern="^(admin|member|viewer)$")


class TenantResponse(BaseModel):
    id: str
    name: str
    external_id: str | None
    role: str
    created_at: str
