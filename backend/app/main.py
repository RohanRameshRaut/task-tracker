"""FastAPI app: routes + uniform JSON errors. Run: uvicorn app.main:app --reload"""
import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .repository import TaskRepository
from .schemas import TaskCreate, TaskOut, TaskUpdate

log = logging.getLogger("tasks")
DEFAULT_DB = os.environ.get("TASK_DB_PATH", str(Path(__file__).resolve().parent.parent / "tasks.db"))
STATUSES = {"todo", "in_progress", "done"}
SORT_FIELDS = {"dueDate", "priority"}


def _error(status: int, code: str, message: str, details: Optional[list] = None) -> JSONResponse:
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(status_code=status, content=body)


def create_app(db_path: Optional[str] = None) -> FastAPI:
    repo = TaskRepository(db_path or DEFAULT_DB)
    repo.init()
    app = FastAPI(title="Task Tracker API")
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(RequestValidationError)
    async def on_validation(_: Request, exc: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]),
                    "message": e["msg"].removeprefix("Value error, ")} for e in exc.errors()]
        return _error(422, "validation_error", "Request validation failed", details)

    @app.exception_handler(StarletteHTTPException)
    async def on_http(_: Request, exc: StarletteHTTPException):
        return _error(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(Exception)
    async def on_unexpected(_: Request, exc: Exception):
        log.exception("Unhandled error")
        return _error(500, "internal_error", "Something went wrong on the server")

    def _get_or_404(task_id: int) -> dict:
        task = repo.get(task_id)
        if task is None:
            raise HTTPException(404, f"Task {task_id} not found")
        return task

    @app.get("/api/tasks", response_model=list[TaskOut])
    def list_tasks(status: Optional[str] = None, sortBy: Optional[str] = None, order: Optional[str] = None,
                   q: Optional[str] = None):
        if status is not None and status not in STATUSES:
            raise HTTPException(400, f"status must be one of: {', '.join(sorted(STATUSES))}")
        if sortBy is not None and sortBy not in SORT_FIELDS:
            raise HTTPException(400, f"sortBy must be one of: {', '.join(sorted(SORT_FIELDS))}")
        if order is not None and order not in {"asc", "desc"}:
            raise HTTPException(400, "order must be 'asc' or 'desc'")
        search = (q or "").strip() or None
        if search and len(search) > 100:
            raise HTTPException(400, "q must be at most 100 characters")
        # Sensible defaults: soonest due date first, highest priority first.
        direction = order or ("desc" if sortBy == "priority" else "asc")
        return repo.list_tasks(status, sortBy, direction, search)

    @app.post("/api/tasks", response_model=TaskOut, status_code=201)
    def create_task(payload: TaskCreate):
        return repo.create(payload.model_dump(mode="json"))

    @app.get("/api/tasks/{task_id}", response_model=TaskOut)
    def get_task(task_id: int):
        return _get_or_404(task_id)

    @app.patch("/api/tasks/{task_id}", response_model=TaskOut)
    def update_task(task_id: int, payload: TaskUpdate):
        changes = payload.model_dump(mode="json", exclude_unset=True)
        if not changes:
            raise HTTPException(400, "Provide at least one field to update")
        updated = repo.update(task_id, changes)
        if updated is None:
            raise HTTPException(404, f"Task {task_id} not found")
        return updated

    @app.delete("/api/tasks/{task_id}", status_code=204)
    def delete_task(task_id: int):
        if not repo.delete(task_id):
            raise HTTPException(404, f"Task {task_id} not found")
        return Response(status_code=204)

    return app


app = create_app()
