import json

from app.features.projects import repository


class ResultStub:
    def fetchall(self):
        return [
            {
                "id": "project-1",
                "name": "Analytics",
                "description": "Analytics workspace",
                "owner": "Test User",
                "tags": json.dumps(["ml", "data"]),
                "accent": "blue",
                "updated_label": "Just now",
            }
        ]


class ConnectionStub:
    def __init__(self):
        self.statement = None
        self.parameters = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, statement, parameters):
        self.statement = statement
        self.parameters = parameters
        return ResultStub()


def test_list_projects_scopes_query_to_active_user_and_tenant(monkeypatch):
    connection = ConnectionStub()
    monkeypatch.setattr(repository, "get_connection", lambda: connection)
    monkeypatch.setattr(repository, "get_current_tenant_id", lambda: "tenant-456")

    projects = repository.list_projects("user-123")

    assert len(projects) == 1
    assert projects[0].model_dump() == {
        "id": "project-1",
        "name": "Analytics",
        "description": "Analytics workspace",
        "owner": "Test User",
        "tags": ["ml", "data"],
        "accent": "blue",
        "updatedLabel": "Just now",
    }
    assert "pm.user_id = ?" in connection.statement
    assert "p.tenant_id = ?" in connection.statement
    assert connection.parameters == ("user-123", "tenant-456")
