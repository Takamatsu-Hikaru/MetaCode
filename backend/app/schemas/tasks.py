from __future__ import annotations

from pydantic import BaseModel


class TaskRead(BaseModel):
    id: str
    workspace_id: str | None
    task_type: str
    status: str
    input_json: str
    result_json: str | None
    error_message: str | None
    created_at: str
    updated_at: str
