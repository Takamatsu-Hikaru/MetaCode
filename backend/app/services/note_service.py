from __future__ import annotations

import json
from uuid import uuid4

from app.core.db import get_connection
from app.services.history_service import create_event
from app.services.task_service import utc_now


def create_note(
    workspace_id: str,
    title: str | None,
    content: str,
    symbol_id: str | None,
    concept_tags: list[str],
    linked_ref_json: str,
) -> dict:
    now = utc_now()
    normalized_concepts = _normalize_concept_tags(concept_tags)
    note = {
        "id": f"note_{uuid4().hex}",
        "workspace_id": workspace_id,
        "title": title,
        "content": content,
        "symbol_id": symbol_id,
        "concept_tags_json": json.dumps(normalized_concepts),
        "linked_ref_json": linked_ref_json,
        "created_at": now,
        "updated_at": now,
    }
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO notes (
                id, workspace_id, title, content, symbol_id, concept_tags_json, linked_ref_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                note["id"],
                note["workspace_id"],
                note["title"],
                note["content"],
                note["symbol_id"],
                note["concept_tags_json"],
                note["linked_ref_json"],
                note["created_at"],
                note["updated_at"],
            ),
        )
    create_event(
        workspace_id=workspace_id,
        event_type="note_saved",
        actor="user",
        symbol_id=symbol_id,
        concept_tags=normalized_concepts,
        payload={
            "note_id": note["id"],
            "title": title,
            "linked_ref_json": linked_ref_json,
        },
    )
    return note


def list_notes(
    workspace_id: str,
    limit: int = 50,
    *,
    symbol_id: str | None = None,
    concept: str | None = None,
) -> list[dict]:
    conditions = ["workspace_id = ?"]
    params: list[object] = [workspace_id]
    if symbol_id:
        conditions.append("symbol_id = ?")
        params.append(symbol_id)
    if concept:
        conditions.append("LOWER(concept_tags_json) LIKE ?")
        params.append(f"%{concept.strip().lower()}%")

    with get_connection() as connection:
        rows = connection.execute(
            f"""
            SELECT * FROM notes
            WHERE {' AND '.join(conditions)}
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (*params, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def _normalize_concept_tags(tags: list[str]) -> list[str]:
    seen: set[str] = set()
    normalized: list[str] = []
    for tag in tags:
        cleaned = tag.strip().lower()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return normalized
