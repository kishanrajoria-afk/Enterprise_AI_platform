from fastapi import HTTPException

from app.features.projects.schemas import ProjectCreate
from app.features.projects.repository import (
    create_project,
    get_project,
    list_projects,
)


def list_project_records(user_id: str):
    return list_projects(user_id)


def get_project_record(project_id: str):
    project = get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def create_project_record(data: ProjectCreate, user):
    try:
        return create_project(data, user.id, user.name)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(status_code=409, detail="Project name already exists")
        raise
