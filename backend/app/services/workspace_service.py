from __future__ import annotations

from uuid import uuid4

from app.core.db import get_connection
from app.services.task_service import utc_now


def create_workspace(name: str, description: str | None) -> dict:
    workspace_id = f"ws_{uuid4().hex}"
    now = utc_now()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO workspaces (id, name, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (workspace_id, name, description, now, now),
        )
    return get_workspace(workspace_id)


def list_workspaces() -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM workspaces ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_workspace(workspace_id: str) -> dict:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM workspaces WHERE id = ?",
            (workspace_id,),
        ).fetchone()
    if row is None:
        raise KeyError(workspace_id)
    return dict(row)
