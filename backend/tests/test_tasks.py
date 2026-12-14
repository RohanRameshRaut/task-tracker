import pytest
from fastapi.testclient import TestClient

from app.main import create_app


# ---- CRUD ---------------------------------------------------------------
def test_create_applies_defaults_and_server_fields(client):
    r = client.post("/api/tasks", json={"title": "  Write tests  "})
    assert r.status_code == 201
    t = r.json()
    assert t["title"] == "Write tests"  # trimmed
    assert (t["status"], t["priority"]) == ("todo", "medium")
    assert t["description"] is None and t["dueDate"] is None
    assert isinstance(t["id"], int) and t["createdAt"] and t["updatedAt"]


def test_get_single_and_list(client, make):
    a, b = make(title="a"), make(title="b")
    assert client.get(f"/api/tasks/{a['id']}").json()["title"] == "a"
    assert {t["id"] for t in client.get("/api/tasks").json()["items"]} == {a["id"], b["id"]}

def test_list_serializes_task_fields_in_camel_case(client, make):
    created = make(title="dated task", dueDate="2030-04-15")
    listed = client.get("/api/tasks").json()["items"][0]

    assert listed["id"] == created["id"]
    assert listed["dueDate"] == "2030-04-15"
    assert listed["createdAt"] == created["createdAt"]
    assert listed["updatedAt"] == created["updatedAt"]
    assert "due_date" not in listed
    assert "created_at" not in listed
    assert "updated_at" not in listed


def test_patch_updates_fields_and_timestamp(client, make):
    t = make(dueDate="2030-01-01", description="x")
    r = client.patch(f"/api/tasks/{t['id']}", json={"status": "done", "dueDate": None})
    assert r.status_code == 200
    u = r.json()
    assert u["status"] == "done" and u["dueDate"] is None and u["description"] == "x"
    assert u["createdAt"] == t["createdAt"] and u["updatedAt"] >= t["updatedAt"]


def test_delete(client, make):
    t = make()
    assert client.delete(f"/api/tasks/{t['id']}").status_code == 204
    assert client.get(f"/api/tasks/{t['id']}").status_code == 404


@pytest.mark.parametrize("method,path", [("get", "/api/tasks/999"), ("delete", "/api/tasks/999")])
def test_missing_task_404_json(client, method, path):
    r = getattr(client, method)(path)
    assert r.status_code == 404 and r.json()["error"]["code"] == "http_error"


def test_patch_missing_task_404(client):
    assert client.patch("/api/tasks/999", json={"title": "x"}).status_code == 404


# ---- Validation ---------------------------------------------------------
@pytest.mark.parametrize("body", [
    {},                                        # missing title
    {"title": ""},
    {"title": "   "},                          # blank after trim
    {"title": "x" * 101},
    {"title": "ok", "description": "d" * 501},
    {"title": "ok", "status": "blocked"},
    {"title": "ok", "priority": "urgent"},
    {"title": "ok", "dueDate": "2025-02-30"},  # not a real date
    {"title": "ok", "dueDate": "2025/01/01"},  # wrong format
    {"title": "ok", "dueDate": "tomorrow"},
    {"title": "ok", "unknown": 1},             # extra field
])
def test_create_rejects_invalid(client, body):
    r = client.post("/api/tasks", json=body)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error" and r.json()["error"]["details"]
    assert client.get("/api/tasks").json()["items"] == []  # nothing saved


def test_boundaries_accepted(client):
    r = client.post("/api/tasks", json={"title": "x" * 100, "description": "d" * 500, "dueDate": "2028-02-29"})
    assert r.status_code == 201  # leap day is a real date


def test_patch_rejects_invalid_and_leaves_task_untouched(client, make):
    t = make(title="keep")
    for body in ({"title": "  "}, {"title": None}, {"status": None}, {"dueDate": "2025-13-01"}):
        assert client.patch(f"/api/tasks/{t['id']}", json=body).status_code == 422
    assert client.get(f"/api/tasks/{t['id']}").json()["title"] == "keep"


def test_patch_empty_body_is_400(client, make):
    assert client.patch(f"/api/tasks/{make()['id']}", json={}).status_code == 400


# ---- Filtering ----------------------------------------------------------
def test_filter_by_status(client, make):
    make(title="a"); make(title="b", status="done"); make(title="c", status="in_progress")
    r = client.get("/api/tasks", params={"status": "done"})
    assert [t["title"] for t in r.json()["items"]] == ["b"]


@pytest.mark.parametrize("params", [{"status": "nope"}, {"sortBy": "title"}, {"order": "sideways"}])
def test_invalid_query_params_400(client, params):
    assert client.get("/api/tasks", params=params).status_code == 400


# ---- Sorting ------------------------------------------------------------
def titles(client, **params):
    return [t["title"] for t in client.get("/api/tasks", params=params).json()["items"]]


def test_sort_priority_uses_rank_not_alphabet(client, make):
    make(title="low", priority="low"); make(title="high", priority="high"); make(title="med", priority="medium")
    assert titles(client, sortBy="priority") == ["high", "med", "low"]  # default: high first
    assert titles(client, sortBy="priority", order="asc") == ["low", "med", "high"]


def test_sort_priority_ties_break_by_due_date_then_id(client, make):
    make(title="b", priority="high", dueDate="2030-02-01")
    make(title="a", priority="high", dueDate="2030-01-01")
    make(title="none", priority="high")
    assert titles(client, sortBy="priority") == ["a", "b", "none"]


def test_sort_due_date_puts_missing_dates_last_both_ways(client, make):
    make(title="none"); make(title="late", dueDate="2030-06-01"); make(title="soon", dueDate="2030-01-01")
    assert titles(client, sortBy="dueDate") == ["soon", "late", "none"]
    assert titles(client, sortBy="dueDate", order="desc") == ["late", "soon", "none"]


def test_filter_and_sort_combine(client, make):
    make(title="x", status="done", priority="low"); make(title="y", status="done", priority="high")
    make(title="z", priority="high")
    assert titles(client, status="done", sortBy="priority") == ["y", "x"]


# ---- Persistence --------------------------------------------------------
def test_data_survives_app_restart(db_path):
    first = TestClient(create_app(db_path))
    auth = first.post("/api/auth/register", json={"email":"persist@example.com","password":"correct-horse-battery123"}).json()
    first.headers.update({"Authorization":"Bearer "+auth["accessToken"]})
    created = first.post("/api/tasks", json={"title": "persist me", "priority": "high"}).json()
    first.patch(f"/api/tasks/{created['id']}", json={"status": "done"})

    second = TestClient(create_app(db_path))
    login = second.post("/api/auth/login", json={"email":"persist@example.com","password":"correct-horse-battery123"}).json()
    second.headers.update({"Authorization":"Bearer "+login["accessToken"]})
    got = second.get(f"/api/tasks/{created['id']}").json()
    assert got["title"] == "persist me" and got["status"] == "done" and got["priority"] == "high"
    assert second.post("/api/tasks", json={"title": "next"}).json()["id"] > created["id"]


# ---- Search -------------------------------------------------------------
def test_search_matches_title_or_description_case_insensitively(client, make):
    make(title="Buy Milk"); make(title="Call bank", description="ask about MILK loan"); make(title="Other")
    assert sorted(titles(client, q="milk")) == ["Buy Milk", "Call bank"]


def test_search_treats_wildcards_literally(client, make):
    make(title="100% done"); make(title="plain"); make(title="a_b")
    assert titles(client, q="%") == ["100% done"]
    assert titles(client, q="_") == ["a_b"]


def test_search_combines_with_filter_and_sort(client, make):
    make(title="milk a", status="done", priority="low"); make(title="milk b", status="done", priority="high")
    make(title="milk c")
    assert titles(client, q="milk", status="done", sortBy="priority") == ["milk b", "milk a"]


def test_blank_search_returns_everything_and_too_long_is_400(client, make):
    make(title="a"); make(title="b")
    assert len(titles(client, q="   ")) == 2
    assert client.get("/api/tasks", params={"q": "x" * 101}).status_code == 400
