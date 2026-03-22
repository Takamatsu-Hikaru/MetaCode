from __future__ import annotations

from pydantic import BaseModel


class PaperRead(BaseModel):
    id: str
    workspace_id: str
    title: str
    file_path: str
    status: str
    parser: str | None
    page_count: int | None
    created_at: str
    updated_at: str


class PaperSectionRead(BaseModel):
    id: str
    paper_id: str
    parent_id: str | None
    title: str
    level: int
    page_start: int | None
    page_end: int | None
    order_index: int


class PaperChunkRead(BaseModel):
    id: str
    paper_id: str
    section_id: str | None
    page: int
    chunk_index: int
    text: str
    char_start: int | None
    char_end: int | None
    token_count: int | None
