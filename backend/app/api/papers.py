from __future__ import annotations

from fastapi import APIRouter

from app.schemas.papers import PaperChunkRead, PaperRead, PaperSectionRead
from app.services.paper_service import list_paper_chunks, list_paper_sections, list_papers


router = APIRouter(prefix="/api/workspaces", tags=["papers"])


@router.get("/{workspace_id}/papers", response_model=list[PaperRead])
def read_papers(workspace_id: str) -> list[PaperRead]:
    return [PaperRead(**item) for item in list_papers(workspace_id)]


@router.get("/{workspace_id}/paper-sections", response_model=list[PaperSectionRead])
def read_paper_sections(workspace_id: str) -> list[PaperSectionRead]:
    return [PaperSectionRead(**item) for item in list_paper_sections(workspace_id)]


@router.get("/{workspace_id}/paper-chunks", response_model=list[PaperChunkRead])
def read_paper_chunks(workspace_id: str) -> list[PaperChunkRead]:
    return [PaperChunkRead(**item) for item in list_paper_chunks(workspace_id)]
