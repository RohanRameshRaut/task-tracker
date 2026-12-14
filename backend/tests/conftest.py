import pytest
from fastapi.testclient import TestClient
from app.main import create_app

@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")

@pytest.fixture
def client(db_path):
    client=TestClient(create_app(db_path))
    response=client.post("/api/auth/register",json={"email":"test@example.com","password":"correct-horse-battery123"})
    assert response.status_code==201,response.text
    client.headers.update({"Authorization":"Bearer "+response.json()["accessToken"]})
    return client

@pytest.fixture
def make(client):
    def _make(**body):
        response=client.post("/api/tasks",json={"title":"t",**body})
        assert response.status_code==201,response.text
        return response.json()
    return _make
