from __future__ import annotations

from pydantic import BaseModel


class RepoRead(BaseModel):
    id: str
    workspace_id: str
    name: str
    root_path: str
    source_type: str
    source_url: str | None
    default_branch: str | None
    commit_hash: str | None
    status: str
    created_at: str
    updated_at: str


class RepoFileNode(BaseModel):
    path: str
    name: str
    kind: str


class RepoFileContent(BaseModel):
    repo_id: str
    path: str
    language: str
    content: str
    line_count: int


class CodeSymbolRead(BaseModel):
    id: str
    repo_id: str
    file_id: str
    parent_symbol_id: str | None
    name: str
    qualified_name: str | None
    kind: str
    start_line: int
    end_line: int
    signature: str | None
    order_index: int
