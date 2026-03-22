from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

from app.core.db import get_connection


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_task(
    *,
    workspace_id: str | None,
    task_type: str,
    input_payload: dict,
    status: str = "queued",
) -> dict:
    task_id = f"task_{uuid4().hex}"
    now = utc_now()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO tasks (
                id, workspace_id, task_type, status, input_json, result_json,
                error_message, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                workspace_id,
                task_type,
                status,
                json.dumps(input_payload),
                None,
                None,
                now,
                now,
            ),
        )
    return get_task(task_id)


def update_task(
    task_id: str,
    *,
    status: str,
    result_payload: dict | None = None,
    error_message: str | None = None,
) -> dict:
    now = utc_now()
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE tasks
            SET status = ?, result_json = ?, error_message = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                status,
                json.dumps(result_payload) if result_payload is not None else None,
                error_message,
                now,
                task_id,
            ),
        )
    return get_task(task_id)


def get_task(task_id: str) -> dict:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
    if row is None:
        raise KeyError(task_id)
    return dict(row)
