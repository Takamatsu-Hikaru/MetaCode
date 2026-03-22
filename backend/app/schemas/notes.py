from __future__ import annotations

from pydantic import BaseModel, Field


class NoteCreate(BaseModel):
    workspace_id: str
    title: str | None = Field(default=None, max_length=200)
    content: str = Field(min_length=1)
    symbol_id: str | None = None
    concept_tags: list[str] = Field(default_factory=list)
    linked_ref_json: str = "{}"


class NoteRead(BaseModel):
    id: str
    workspace_id: str
    title: str | None
    content: str
    symbol_id: str | None
    concept_tags_json: str
    linked_ref_json: str
    created_at: str
    updated_at: str
