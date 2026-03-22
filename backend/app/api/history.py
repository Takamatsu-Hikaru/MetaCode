from __future__ import annotations

from fastapi import APIRouter

from app.schemas.history import LearningEventRead
from app.services.history_service import list_events


router = APIRouter(prefix="/api", tags=["history"])


@router.get("/workspaces/{workspace_id}/history", response_model=list[LearningEventRead])
def read_history(
    workspace_id: str,
    symbol_id: str | None = None,
    concept: str | None = None,
) -> list[LearningEventRead]:
    return [
        LearningEventRead(**item)
        for item in list_events(workspace_id, symbol_id=symbol_id, concept=concept)
    ]
