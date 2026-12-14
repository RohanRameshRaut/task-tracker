import time
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


def _elapsed_ms(start: float) -> float:
    return (time.perf_counter() - start) * 1000


@pytest.mark.slow
def test_10000_tasks_list_filter_sort_and_search(db_path):
    client = TestClient(create_app(db_path))
    auth = client.post("/api/auth/register", json={"email":"scale@example.com","password":"correct-horse-battery123"}).json()
    client.headers.update({"Authorization":"Bearer "+auth["accessToken"]})

    statuses = ["todo", "in_progress", "done"]
    priorities = ["low", "medium", "high"]
    due_dates = ["2030-01-15", "2030-03-01", "2030-06-30", None]

    # 1. Seed 10,000 tasks
    t0 = time.perf_counter()
    for i in range(10_000):
        payload = {
            "title": f"Task {i:05d} - {'Buy Milk' if i % 25 == 0 else 'General item'}",
            "description": f"Benchmark entry #{i}",
            "status": statuses[i % len(statuses)],
            "priority": priorities[i % len(priorities)],
        }
        due = due_dates[i % len(due_dates)]
        if due is not None:
            payload["dueDate"] = due

        resp = client.post("/api/tasks", json=payload)
        assert resp.status_code == 201, resp.text
    seed_ms = _elapsed_ms(t0)

    # 2. Full list read (10,000 tasks)
    t1 = time.perf_counter()
    all_resp = client.get("/api/tasks")
    all_ms = _elapsed_ms(t1)
    assert all_resp.status_code == 200
    assert all_resp.json()["total"] == 10_000 and len(all_resp.json()["items"]) == 50

    # 3. Filtered read by status
    t2 = time.perf_counter()
    status_resp = client.get("/api/tasks", params={"status": "done"})
    status_ms = _elapsed_ms(t2)
    assert status_resp.status_code == 200
    assert status_resp.json()["total"] > 0

    # 4. Sorted reads (priority and dueDate)
    t3 = time.perf_counter()
    prio_resp = client.get("/api/tasks", params={"sortBy": "priority", "order": "desc"})
    prio_ms = _elapsed_ms(t3)
    assert prio_resp.status_code == 200
    assert prio_resp.json()["total"] == 10_000 and len(prio_resp.json()["items"]) == 50

    t4 = time.perf_counter()
    due_resp = client.get("/api/tasks", params={"sortBy": "dueDate", "order": "asc"})
    due_ms = _elapsed_ms(t4)
    assert due_resp.status_code == 200
    assert due_resp.json()["total"] == 10_000 and len(due_resp.json()["items"]) == 50

    # 5. Search query (q) combined with filter and sort
    t5 = time.perf_counter()
    search_resp = client.get(
        "/api/tasks",
        params={"q": "Milk", "status": "done", "sortBy": "priority"},
    )
    search_ms = _elapsed_ms(t5)
    assert search_resp.status_code == 200

    print(
        f"\n10,000-task timings -> seed: {seed_ms:.1f} ms | "
        f"GET /api/tasks: {all_ms:.1f} ms | "
        f"status filter: {status_ms:.1f} ms | "
        f"sort priority: {prio_ms:.1f} ms | "
        f"sort dueDate: {due_ms:.1f} ms | "
        f"search+filter+sort: {search_ms:.1f} ms"
    )