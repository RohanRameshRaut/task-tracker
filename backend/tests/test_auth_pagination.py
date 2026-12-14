from fastapi.testclient import TestClient
from app.main import create_app

def register(client,email):
    response=client.post("/api/auth/register",json={"email":email,"password":"correct-horse-battery"})
    assert response.status_code==201
    client.headers.update({"Authorization":"Bearer "+response.json()["accessToken"]})

def test_tasks_require_authentication(db_path):
    client=TestClient(create_app(db_path))
    response=client.get("/api/tasks")
    assert response.status_code==401

def test_users_cannot_read_or_modify_each_others_tasks(db_path):
    first=TestClient(create_app(db_path)); register(first,"first@example.com")
    task=first.post("/api/tasks",json={"title":"private task"}).json()
    second=TestClient(create_app(db_path)); register(second,"second@example.com")
    assert second.get(f"/api/tasks/{task['id']}").status_code==404
    assert second.patch(f"/api/tasks/{task['id']}",json={"title":"stolen"}).status_code==404
    assert second.delete(f"/api/tasks/{task['id']}").status_code==404
    assert first.get(f"/api/tasks/{task['id']}").json()["title"]=="private task"

def test_pagination_returns_stable_pages_and_total(client,make):
    for i in range(7): make(title=f"task {i}")
    first=client.get("/api/tasks",params={"limit":3,"offset":0}).json()
    second=client.get("/api/tasks",params={"limit":3,"offset":3}).json()
    assert first["total"]==7 and second["total"]==7
    assert len(first["items"])==3 and len(second["items"])==3
    assert not ({x["id"] for x in first["items"]}&{x["id"] for x in second["items"]})
    assert client.get("/api/tasks",params={"limit":101}).status_code==422

def test_duplicate_email_rejected(db_path):
    client=TestClient(create_app(db_path)); register(client,"same@example.com")
    response=client.post("/api/auth/register",json={"email":"SAME@example.com","password":"correct-horse-battery"})
    assert response.status_code==409
