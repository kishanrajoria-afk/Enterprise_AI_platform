from fastapi.testclient import TestClient
import pytest

from app.core import security_middleware
from app.main import app


def pytest_configure() -> None:
    app.openapi_schema = None


client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_test_rate_limit_windows():
    with security_middleware._local_lock:
        security_middleware._local_windows.clear()
