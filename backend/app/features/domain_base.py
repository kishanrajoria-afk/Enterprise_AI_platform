from pydantic import BaseModel, Field


class DomainCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    project_id: str | None = None
    data: dict = Field(default_factory=dict)


class DomainUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    project_id: str | None = None
    data: dict | None = None


class DomainResource(BaseModel):
    id: str
    domain: str
    name: str
    description: str
    project_id: str | None
    owner_id: str | None
    data: dict
    created_at: str
    updated_at: str
