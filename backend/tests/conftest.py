import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def client(db_path):
    return TestClient(create_app(db_path))


@pytest.fixture
def make(client):
    def _make(**body):
        r = client.post("/api/tasks", json={"title": "t", **body})
        assert r.status_code == 201, r.text
        return r.json()
    return _make
