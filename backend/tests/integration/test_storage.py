import uuid

from fastapi.testclient import TestClient

from app.core import object_storage
from app.db.database import get_connection
from app.main import app

client = TestClient(app)


def _member_headers() -> dict[str, str]:
    email = f"storage_{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": "Storage User", "password": "strong-password"},
    )
    assert response.status_code == 201
    with get_connection() as connection:
        connection.execute("UPDATE users SET role = 'member' WHERE email = ?", (email,))
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_storage_upload_download_and_size_limit(monkeypatch):
    headers = _member_headers()
    objects = {}
    monkeypatch.setattr(object_storage.settings, "object_storage_enabled", True)
    monkeypatch.setattr(object_storage.settings, "object_storage_bucket", "test-bucket")
    monkeypatch.setattr(object_storage.settings, "object_storage_max_upload_bytes", 6)
    monkeypatch.setattr(
        "app.features.storage.routes.put_bytes",
        lambda key, content, content_type: objects.__setitem__(key, content),
    )
    monkeypatch.setattr(
        "app.features.storage.routes.get_bytes",
        lambda key: objects[key],
    )
    monkeypatch.setattr(
        "app.features.storage.routes.delete_storage_object",
        lambda key: objects.pop(key, None),
    )

    uploaded = client.post(
        "/api/v1/storage",
        data={"category": "datasets"},
        files={"file": (r"..\private\test.csv", b"data", "text/csv")},
        headers=headers,
    )
    assert uploaded.status_code == 201
    assert uploaded.json()["file_name"] == "test.csv"

    download = client.get(
        f"/api/v1/storage/{uploaded.json()['id']}/download",
        headers=headers,
    )
    assert download.status_code == 200
    assert download.content == b"data"

    oversized = client.post(
        "/api/v1/storage",
        data={"category": "datasets"},
        files={"file": ("large.csv", b"1234567", "text/csv")},
        headers=headers,
    )
    assert oversized.status_code == 413
    assert len(objects) == 1
