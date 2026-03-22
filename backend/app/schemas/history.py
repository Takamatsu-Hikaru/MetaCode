from __future__ import annotations

from pydantic import BaseModel


class LearningEventRead(BaseModel):
    id: str
    workspace_id: str
    event_type: str
    actor: str
    symbol_id: str | None
    concept_tags_json: str
    payload_json: str
    created_at: str
