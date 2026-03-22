from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.core.db import get_connection
from app.services.paper_service import parse_pdf_into_chunks
from app.services.repo_service import index_repo
from app.services.task_service import create_task, update_task, utc_now
from app.services.workspace_service import get_workspace


def import_paper(workspace_id: str, file_path: str, title: str | None) -> tuple[dict, dict]:
    get_workspace(workspace_id)
    source_path = Path(file_path).expanduser().resolve()
    if not source_path.exists() or not source_path.is_file():
        raise FileNotFoundError(file_path)
    if source_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported in V1.")

    paper_id = f"paper_{uuid4().hex}"
    now = utc_now()
    record = {
        "id": paper_id,
        "workspace_id": workspace_id,
        "title": title or source_path.stem,
        "file_path": str(source_path),
        "status": "imported",
        "parser": None,
        "page_count": None,
        "created_at": now,
        "updated_at": now,
    }
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO papers (
                id, workspace_id, title, file_path, status, parser, page_count,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"],
                record["workspace_id"],
                record["title"],
                record["file_path"],
                record["status"],
                record["parser"],
                record["page_count"],
                record["created_at"],
                record["updated_at"],
            ),
        )

    task = create_task(
        workspace_id=workspace_id,
        task_type="parse_paper",
        input_payload={"paper_id": paper_id, "file_path": str(source_path)},
        status="running",
    )
    parse_summary = parse_pdf_into_chunks(paper_id, str(source_path))
    completed_task = update_task(
        task["id"],
        status="completed",
        result_payload={
            **parse_summary,
            "status": "indexed",
        },
    )
    return record, completed_task


def import_repo(workspace_id: str, root_path: str, name: str | None) -> tuple[dict, dict]:
    get_workspace(workspace_id)
    repo_path = Path(root_path).expanduser().resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        raise FileNotFoundError(root_path)

    repo_id = f"repo_{uuid4().hex}"
    now = utc_now()
    record = {
        "id": repo_id,
        "workspace_id": workspace_id,
        "name": name or repo_path.name,
        "root_path": str(repo_path),
        "source_type": "local",
        "source_url": None,
        "default_branch": None,
        "commit_hash": None,
        "status": "imported",
        "created_at": now,
        "updated_at": now,
    }
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO repos (
                id, workspace_id, name, root_path, source_type, source_url,
                default_branch, commit_hash, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"],
                record["workspace_id"],
                record["name"],
                record["root_path"],
                record["source_type"],
                record["source_url"],
                record["default_branch"],
                record["commit_hash"],
                record["status"],
                record["created_at"],
                record["updated_at"],
            ),
        )

    task = create_task(
        workspace_id=workspace_id,
        task_type="index_repo",
        input_payload={"repo_id": repo_id, "root_path": str(repo_path)},
        status="running",
    )
    index_summary = index_repo(repo_id, str(repo_path))
    completed_task = update_task(
        task["id"],
        status="completed",
        result_payload={
            "repo_id": repo_id,
            "status": "indexed",
            **index_summary,
        },
    )
    return record, completed_task
