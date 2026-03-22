from __future__ import annotations

from pydantic import BaseModel


class OutlineNodeRead(BaseModel):
    id: str
    workspace_id: str
    parent_id: str | None
    node_type: str
    title: str
    summary: str
    order_index: int
    reference_json: str
    created_at: str
