from __future__ import annotations

from fastapi import APIRouter

from app.schemas.notes import NoteCreate, NoteRead
from app.services.note_service import create_note, list_notes


router = APIRouter(prefix="/api", tags=["notes"])


@router.post("/notes", response_model=NoteRead, status_code=201)
def create_note_endpoint(payload: NoteCreate) -> NoteRead:
    return NoteRead(
        **create_note(
            workspace_id=payload.workspace_id,
            title=payload.title,
            content=payload.content,
            symbol_id=payload.symbol_id,
            concept_tags=payload.concept_tags,
            linked_ref_json=payload.linked_ref_json,
        )
    )


@router.get("/workspaces/{workspace_id}/notes", response_model=list[NoteRead])
def read_notes(
    workspace_id: str,
    symbol_id: str | None = None,
    concept: str | None = None,
) -> list[NoteRead]:
    return [
        NoteRead(**item)
        for item in list_notes(workspace_id, symbol_id=symbol_id, concept=concept)
    ]
