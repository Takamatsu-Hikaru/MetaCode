from __future__ import annotations

from pydantic import BaseModel, Field


class QuizGenerateRequest(BaseModel):
    workspace_id: str
    explanation_id: str


class QuizRead(BaseModel):
    id: str
    workspace_id: str
    explanation_id: str | None
    quiz_type: str
    prompt: str
    expected_answer_json: str
    symbol_id: str | None
    concept_tags_json: str
    created_at: str


class QuizResponse(BaseModel):
    quiz_id: str
    quiz_type: str
    prompt: str
    hints: list[str]


class QuizCheckRequest(BaseModel):
    workspace_id: str
    quiz_id: str
    answer_text: str = Field(min_length=1)


class QuizCheckResponse(BaseModel):
    attempt_id: str
    score: float
    feedback: str
