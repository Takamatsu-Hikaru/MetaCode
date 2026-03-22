from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.tasks import TaskRead
from app.schemas.workspaces import (
    ImportResponse,
    PaperImportRequest,
    RepoImportRequest,
    WorkspaceCreate,
    WorkspaceRead,
)
from app.services.import_service import import_paper, import_repo
from app.services.workspace_service import create_workspace, get_workspace, list_workspaces


router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceRead])
def read_workspaces() -> list[WorkspaceRead]:
    return [WorkspaceRead(**item) for item in list_workspaces()]


@router.post("", response_model=WorkspaceRead, status_code=201)
def create_workspace_endpoint(payload: WorkspaceCreate) -> WorkspaceRead:
    workspace = create_workspace(payload.name, payload.description)
    return WorkspaceRead(**workspace)


@router.get("/{workspace_id}", response_model=WorkspaceRead)
def read_workspace(workspace_id: str) -> WorkspaceRead:
    try:
        workspace = get_workspace(workspace_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workspace not found") from exc
    return WorkspaceRead(**workspace)


@router.post("/{workspace_id}/papers/import", response_model=ImportResponse, status_code=201)
def import_paper_endpoint(
    workspace_id: str,
    payload: PaperImportRequest,
) -> ImportResponse:
    try:
        paper, task = import_paper(workspace_id, payload.file_path, payload.title)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workspace not found") from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=f"PDF not found: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ImportResponse(entity_id=paper["id"], task=TaskRead(**task))


@router.post(
    "/{workspace_id}/repos/import-local",
    response_model=ImportResponse,
    status_code=201,
)
def import_repo_endpoint(
    workspace_id: str,
    payload: RepoImportRequest,
) -> ImportResponse:
    try:
        repo, task = import_repo(workspace_id, payload.root_path, payload.name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workspace not found") from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=f"Repo not found: {exc}") from exc
    return ImportResponse(entity_id=repo["id"], task=TaskRead(**task))
