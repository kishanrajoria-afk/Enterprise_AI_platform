import pytest
from fastapi import HTTPException

from app.features.projects import service
from app.features.projects.schemas import ProjectCreate


class UserStub:
    id = "user-123"
    name = "Test User"


def test_create_project_record_calls_repository(monkeypatch):
    expected = object()
    captured = {}

    def create_project(data, owner_id, owner_name):
        captured.update(data=data, owner_id=owner_id, owner_name=owner_name)
        return expected

    monkeypatch.setattr(service, "create_project", create_project)
    data = ProjectCreate(name="unit-project")

    assert service.create_project_record(data, UserStub()) is expected
    assert captured == {
        "data": data,
        "owner_id": UserStub.id,
        "owner_name": UserStub.name,
    }


def test_create_project_record_maps_duplicate_name_to_conflict(monkeypatch):
    def create_project(*_args):
        raise RuntimeError("UNIQUE constraint failed: projects.name")

    monkeypatch.setattr(service, "create_project", create_project)

    with pytest.raises(HTTPException) as error:
        service.create_project_record(ProjectCreate(name="duplicate"), UserStub())

    assert error.value.status_code == 409
    assert error.value.detail == "Project name already exists"


def test_create_project_record_propagates_unexpected_repository_errors(monkeypatch):
    failure = RuntimeError("database unavailable")

    def create_project(*_args):
        raise failure

    monkeypatch.setattr(service, "create_project", create_project)

    with pytest.raises(RuntimeError) as error:
        service.create_project_record(ProjectCreate(name="project"), UserStub())

    assert error.value is failure


def test_get_project_record_returns_not_found_for_missing_project(monkeypatch):
    monkeypatch.setattr(service, "get_project", lambda _project_id: None)

    with pytest.raises(HTTPException) as error:
        service.get_project_record("missing")

    assert error.value.status_code == 404
