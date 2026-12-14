"""FastAPI routes with bearer authentication and per-user task isolation."""
import logging
import os
import re
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException as StarletteHTTPException

from .repository import TaskRepository
from .schemas import TaskCreate, TaskOut, TaskUpdate
from .security import create_access_token, decode_access_token, hash_password, verify_password

log = logging.getLogger("tasks")
DEFAULT_DB = os.environ.get("TASK_DB_PATH", str(Path(__file__).resolve().parent.parent / "tasks.db"))
DATABASE_URL = os.environ.get("DATABASE_URL", "")
SECRET = os.environ.get("TASK_SECRET_KEY", "development-only-change-me")
if os.environ.get("ENVIRONMENT") == "production" and SECRET == "development-only-change-me":
    raise RuntimeError("TASK_SECRET_KEY must be set in production")
security = HTTPBearer(auto_error=False)

def _error(status, code, message, details=None):
    body={"error":{"code":code,"message":message}}
    if details: body["error"]["details"]=details
    return JSONResponse(status_code=status,content=body)

def create_app(db_path: Optional[str] = None) -> FastAPI:
    path = db_path or (DATABASE_URL.removeprefix("sqlite:///") if DATABASE_URL.startswith("sqlite:///") else DEFAULT_DB)
    if DATABASE_URL and not DATABASE_URL.startswith("sqlite:///"):
        raise RuntimeError("This release currently supports SQLite only; PostgreSQL adapter is required before setting a PostgreSQL DATABASE_URL.")
    repository = TaskRepository(path)
    repository.init()
    app=FastAPI(title="Task Tracker API",version="2.0.0")
    origins=[x.strip() for x in os.environ.get("CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()]
    app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=["GET","POST","PATCH","DELETE"],allow_headers=["Authorization","Content-Type"])

    @app.exception_handler(RequestValidationError)
    async def on_validation(_: Request,exc: RequestValidationError):
        details=[{"field":".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]),"message":e["msg"].removeprefix("Value error, ")} for e in exc.errors()]
        return _error(422,"validation_error","Request validation failed",details)

    @app.exception_handler(StarletteHTTPException)
    async def on_http(_: Request,exc: StarletteHTTPException):
        return _error(exc.status_code,"http_error",str(exc.detail))

    @app.exception_handler(Exception)
    async def on_unexpected(_: Request,exc: Exception):
        log.exception("Unhandled error")
        return _error(500,"internal_error","Something went wrong on the server")

    def current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if credentials is None: raise HTTPException(401,"Authentication required")
        user_id=decode_access_token(credentials.credentials,SECRET)
        user=repository.get_user(user_id) if user_id is not None else None
        if user is None: raise HTTPException(401,"Invalid or expired access token")
        return user

    @app.post("/api/auth/register",status_code=201)
    def register(payload: dict):
        email=payload.get("email","")
        password=payload.get("password","")
        if not isinstance(email,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]{2,}",email.strip()):
            raise HTTPException(422,"A valid email address is required")
        if not isinstance(password,str) or len(password)<8 or len(password)>128 or not re.search(r"[A-Za-z]",password) or not re.search(r"[0-9]",password):
            raise HTTPException(422,"Password must be 8 to 128 characters and contain at least one letter and one number")
        try: user=repository.create_user(email.strip(),hash_password(password))
        except Exception as exc:
            if "UNIQUE" in str(exc): raise HTTPException(409,"An account with this email already exists")
            raise
        return {"accessToken":create_access_token(user["id"],SECRET),"tokenType":"bearer","user":user}

    @app.post("/api/auth/login")
    def login(payload: dict):
        user=repository.get_user_by_email(str(payload.get("email","")).strip())
        if user is None or not verify_password(str(payload.get("password","")),user["password_hash"]):
            raise HTTPException(401,"Email or password is incorrect")
        public={"id":user["id"],"email":user["email"]}
        return {"accessToken":create_access_token(user["id"],SECRET),"tokenType":"bearer","user":public}

    @app.get("/api/auth/me")
    def me(user=Depends(current_user)): return user

    @app.get("/api/tasks")
    def list_tasks(status: Optional[str]=None,sortBy: Optional[str]=None,order: Optional[str]=None,
                   q: Optional[str]=None,limit: int=Query(50,ge=1,le=100),offset: int=Query(0,ge=0),
                   user=Depends(current_user)):
        if status is not None and status not in {"todo","in_progress","done"}: raise HTTPException(400,"Invalid status")
        if sortBy is not None and sortBy not in {"dueDate","priority"}: raise HTTPException(400,"Invalid sortBy")
        if order is not None and order not in {"asc","desc"}: raise HTTPException(400,"order must be asc or desc")
        search=(q or "").strip() or None
        if search and len(search)>100: raise HTTPException(400,"q must be at most 100 characters")
        page = repository.list_tasks(
            user["id"],
            status,
            sortBy,
            order or ("desc" if sortBy == "priority" else "asc"),
            search,
            limit,
            offset,
        )
        page["items"] = [
            TaskOut.model_validate(task).model_dump(mode="json", by_alias=True)
            for task in page["items"]
        ]
        return page

    @app.post("/api/tasks",response_model=TaskOut,status_code=201)
    def create_task(payload: TaskCreate,user=Depends(current_user)):
        return repository.create(user["id"],payload.model_dump(mode="json"))

    @app.get("/api/tasks/{task_id}",response_model=TaskOut)
    def get_task(task_id:int,user=Depends(current_user)):
        task=repository.get(task_id,user["id"])
        if task is None: raise HTTPException(404,"Task not found")
        return task

    @app.patch("/api/tasks/{task_id}",response_model=TaskOut)
    def update_task(task_id:int,payload:TaskUpdate,user=Depends(current_user)):
        changes=payload.model_dump(mode="json",exclude_unset=True)
        if not changes: raise HTTPException(400,"Provide at least one field to update")
        task=repository.update(task_id,user["id"],changes)
        if task is None: raise HTTPException(404,"Task not found")
        return task

    @app.delete("/api/tasks/{task_id}",status_code=204)
    def delete_task(task_id:int,user=Depends(current_user)):
        if not repository.delete(task_id,user["id"]): raise HTTPException(404,"Task not found")
        return Response(status_code=204)
    return app

app=create_app()
