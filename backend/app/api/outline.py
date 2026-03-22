from __future__ import annotations

from fastapi import APIRouter

from app.schemas.outline import OutlineNodeRead
from app.services.outline_service import build_outline, list_outline_nodes


router = APIRouter(prefix="/api/workspaces", tags=["outline"])


@router.post("/{workspace_id}/build-outline", response_model=list[OutlineNodeRead])
def build_outline_endpoint(workspace_id: str) -> list[OutlineNodeRead]:
    return [OutlineNodeRead(**item) for item in build_outline(workspace_id)]


@router.get("/{workspace_id}/outline", response_model=list[OutlineNodeRead])
def read_outline(workspace_id: str) -> list[OutlineNodeRead]:
    return [OutlineNodeRead(**item) for item in list_outline_nodes(workspace_id)]
