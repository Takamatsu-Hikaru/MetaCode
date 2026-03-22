from __future__ import annotations

from pydantic import BaseModel, Field


class ExplainSelectionRequest(BaseModel):
    workspace_id: str
    repo_id: str
    file_path: str = Field(min_length=1)
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    user_question: str | None = None


class ReferenceRead(BaseModel):
    kind: str
    id: str


class LinkedPaperChunkRead(BaseModel):
    id: str
    paper_id: str
    page: int
    text_preview: str


class CodeLocationRead(BaseModel):
    repo_id: str
    file_path: str
    start_line: int
    end_line: int
    symbol_id: str | None = None


class ExplanationRead(BaseModel):
    id: str
    workspace_id: str
    selection_kind: str
    selection_ref_json: str
    user_question: str | None
    summary: str
    detailed_explanation: str
    reference_json: str
    suggested_questions_json: str
    created_at: str


class ExplainSelectionResponse(BaseModel):
    explanation_id: str
    summary: str
    detailed_explanation: str
    references: list[ReferenceRead]
    linked_paper_chunks: list[LinkedPaperChunkRead]
    code_location: CodeLocationRead
    suggested_questions: list[str]
