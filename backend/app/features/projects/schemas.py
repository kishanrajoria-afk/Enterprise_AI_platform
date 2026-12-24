from enum import Enum

from pydantic import BaseModel, Field


class ProjectRole(str, Enum):
    owner = "owner"
    admin = "admin"
    member = "member"
    viewer = "viewer"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=2000)
    owner: str = Field(default="demo", min_length=1, max_length=100)
    tags: list[str] = Field(default_factory=list)
    accent: str = Field(default="blue", max_length=20)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    owner: str | None = Field(default=None, min_length=1, max_length=100)
    tags: list[str] | None = None
    accent: str | None = Field(default=None, max_length=20)


class Project(BaseModel):
    id: str
    name: str
    description: str
    owner: str
    tags: list[str]
    accent: str
    updatedLabel: str


class ProjectMemberCreate(BaseModel):
    user_id: str | None = None
    email: str | None = None
    role: ProjectRole = ProjectRole.member


class ProjectMemberUpdate(BaseModel):
    role: ProjectRole


class ProjectMember(BaseModel):
    id: str
    email: str
    name: str
    role: ProjectRole
