"""Pydantic v2 models: the API contract and the single source of validation rules."""
import re
from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from pydantic.alias_generators import to_camel


class Status(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CamelModel(BaseModel):
    """snake_case in Python, camelCase on the wire. Unknown fields are rejected."""
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class _TaskRules(CamelModel):
    """Field rules shared by create and update."""

    @field_validator("title", check_fields=False)
    @classmethod
    def _title(cls, v: Optional[str]) -> str:
        if v is None:
            raise ValueError("title cannot be null")
        v = v.strip()
        if not v:
            raise ValueError("title must not be empty")
        if len(v) > 100:
            raise ValueError("title must be at most 100 characters")
        return v

    @field_validator("description", check_fields=False)
    @classmethod
    def _description(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        if len(v) > 500:
            raise ValueError("description must be at most 500 characters")
        return v or None

    @field_validator("due_date", check_fields=False)
    @classmethod
    def _due_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if not _DATE_RE.match(v):
            raise ValueError("dueDate must use the format YYYY-MM-DD")
        try:
            date.fromisoformat(v)  # rejects e.g. 2025-02-30
        except ValueError:
            raise ValueError("dueDate must be a real calendar date")
        return v


class TaskCreate(_TaskRules):
    title: str
    description: Optional[str] = None
    status: Status = Status.todo
    priority: Priority = Priority.medium
    due_date: Optional[str] = None


class TaskUpdate(_TaskRules):
    """Partial update (PATCH). Omitted = unchanged; null clears description/dueDate."""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Status] = None
    priority: Optional[Priority] = None
    due_date: Optional[str] = None

    @model_validator(mode="after")
    def _no_null_required(self):
        for name in ("status", "priority"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class TaskOut(CamelModel):
    # Internal ownership metadata is never serialized to API clients.
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")
    id: int
    title: str
    description: Optional[str]
    status: Status
    priority: Priority
    due_date: Optional[str]
    created_at: str
    updated_at: str
