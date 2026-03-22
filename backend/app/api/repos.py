from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.repos import CodeSymbolRead, RepoFileContent, RepoFileNode, RepoRead
from app.services.repo_service import (
    get_file_content,
    get_repo_tree,
    list_repos,
    list_symbols_for_file,
)


router = APIRouter(prefix="/api", tags=["repos"])


@router.get("/workspaces/{workspace_id}/repos", response_model=list[RepoRead])
def read_repos(workspace_id: str) -> list[RepoRead]:
    return [RepoRead(**item) for item in list_repos(workspace_id)]


@router.get("/repos/{repo_id}/tree", response_model=list[RepoFileNode])
def read_repo_tree(repo_id: str) -> list[RepoFileNode]:
    return [RepoFileNode(**item) for item in get_repo_tree(repo_id)]


@router.get("/repos/{repo_id}/file-content", response_model=RepoFileContent)
def read_repo_file_content(repo_id: str, path: str) -> RepoFileContent:
    try:
        payload = get_file_content(repo_id, path)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Repo not found") from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"File not found: {exc}") from exc
    return RepoFileContent(**payload)


@router.get("/repos/{repo_id}/symbols", response_model=list[CodeSymbolRead])
def read_repo_symbols(repo_id: str, path: str) -> list[CodeSymbolRead]:
    return [CodeSymbolRead(**item) for item in list_symbols_for_file(repo_id, path)]
