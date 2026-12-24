from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import (
    get_current_user,
    require_api_scopes,
    require_project_role,
    require_roles,
)
from app.features.projects.schemas import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    ProjectMember,
    ProjectMemberCreate,
    ProjectMemberUpdate,
)
from app.features.auth.repository import get_user_by_email, get_user_by_id
from app.features.auth.schemas import UserRole
from app.features.projects.repository import (
    add_project_member,
    delete_project,
    get_project_member_role,
    get_project_members,
    remove_project_member,
    update_project,
    update_project_member,
)
from app.features.projects.service import (
    create_project_record,
    get_project_record,
    list_project_records,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get(
    "",
    response_model=list[Project],
)
def list_projects(
    user=Depends(require_roles(UserRole.admin, UserRole.member, UserRole.viewer)),
    scope_user=Depends(require_api_scopes("projects:read")),
):
    return list_project_records(user.id)


@router.get(
    "/{project_id}",
    response_model=Project,
)
def get_project(
    project_id: str,
    user=Depends(require_project_role("owner", "admin", "member", "viewer")),
    scope_user=Depends(require_api_scopes("projects:read")),
):
    return get_project_record(project_id)


@router.post(
    "",
    response_model=Project,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    data: ProjectCreate,
    user=Depends(require_roles(UserRole.admin, UserRole.member)),
    scope_user=Depends(require_api_scopes("projects:write")),
):
    return create_project_record(data, user)


@router.patch(
    "/{project_id}",
    response_model=Project,
)
def update_project_record(
    project_id: str,
    data: ProjectUpdate,
    user=Depends(require_project_role("owner", "admin")),
    scope_user=Depends(require_api_scopes("projects:write")),
):
    project = update_project(project_id, data)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_project_record(
    project_id: str,
    user=Depends(require_project_role("owner")),
    scope_user=Depends(require_api_scopes("projects:write")),
):
    if not delete_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    return None


@router.get(
    "/{project_id}/members",
    response_model=list[ProjectMember],
)
def list_project_members(
    project_id: str,
    user=Depends(require_project_role("owner", "admin", "member", "viewer")),
    scope_user=Depends(require_api_scopes("projects:read")),
):
    return get_project_members(project_id)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMember,
    status_code=status.HTTP_201_CREATED,
)
def add_project_member_record(
    project_id: str,
    data: ProjectMemberCreate,
    user=Depends(require_project_role("owner", "admin")),
    scope_user=Depends(require_api_scopes("projects:admin")),
):
    target = None
    if data.user_id:
        target = get_user_by_id(data.user_id)
    elif data.email:
        target = get_user_by_email(data.email)
        if target:
            target = get_user_by_id(target["id"])
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    if data.role == "owner":
        raise HTTPException(status_code=400, detail="Owner role cannot be assigned")
    add_project_member(project_id, target.id, data.role.value)
    members = get_project_members(project_id)
    member = next((item for item in members if item["id"] == target.id), None)
    if member is None:
        raise HTTPException(status_code=500, detail="Unable to add project member")
    return member


@router.patch(
    "/{project_id}/members/{member_id}",
    response_model=ProjectMember,
)
def update_project_member_record(
    project_id: str,
    member_id: str,
    data: ProjectMemberUpdate,
    user=Depends(require_project_role("owner", "admin")),
    scope_user=Depends(require_api_scopes("projects:admin")),
):
    if get_project_member_role(project_id, member_id) is None:
        raise HTTPException(status_code=404, detail="Project member not found")
    if data.role == "owner":
        raise HTTPException(status_code=400, detail="Owner role cannot be assigned")
    if not update_project_member(project_id, member_id, data.role.value):
        raise HTTPException(status_code=404, detail="Project member not found")
    members = get_project_members(project_id)
    member = next((item for item in members if item["id"] == member_id), None)
    if member is None:
        raise HTTPException(status_code=404, detail="Project member not found")
    return member


@router.delete(
    "/{project_id}/members/{member_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_project_member_record(
    project_id: str,
    member_id: str,
    user=Depends(require_project_role("owner", "admin")),
    scope_user=Depends(require_api_scopes("projects:admin")),
):
    role = get_project_member_role(project_id, member_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Project member not found")
    if role == "owner":
        raise HTTPException(status_code=400, detail="Project owner cannot be removed")
    if not remove_project_member(project_id, member_id):
        raise HTTPException(status_code=404, detail="Project member not found")
    return None
