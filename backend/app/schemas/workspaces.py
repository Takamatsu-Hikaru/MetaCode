from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.tasks import TaskRead


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)


class WorkspaceRead(BaseModel):
    id: str
    name: str
    description: str | None
    created_at: str
    updated_at: str


class PaperImportRequest(BaseModel):
    file_path: str = Field(min_length=1)
    title: str | None = None


class RepoImportRequest(BaseModel):
    root_path: str = Field(min_length=1)
    name: str | None = None


class ImportResponse(BaseModel):
    entity_id: str
    task: TaskRead
