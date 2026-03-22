from __future__ import annotations

import json
from uuid import uuid4

from app.core.db import get_connection
from app.services.task_service import utc_now


def create_event(
    *,
    workspace_id: str,
    event_type: str,
    actor: str,
    symbol_id: str | None = None,
    concept_tags: list[str] | None = None,
    payload: dict,
) -> dict:
    normalized_concepts = _normalize_concept_tags(concept_tags or [])
    event = {
        "id": f"event_{uuid4().hex}",
        "workspace_id": workspace_id,
        "event_type": event_type,
        "actor": actor,
        "symbol_id": symbol_id,
        "concept_tags_json": json.dumps(normalized_concepts),
        "payload_json": json.dumps(payload),
        "created_at": utc_now(),
    }
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO learning_events (
                id, workspace_id, event_type, actor, symbol_id, concept_tags_json, payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event["id"],
                event["workspace_id"],
                event["event_type"],
                event["actor"],
                event["symbol_id"],
                event["concept_tags_json"],
                event["payload_json"],
                event["created_at"],
            ),
        )
    return event


def list_events(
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
            SELECT * FROM learning_events
            WHERE {' AND '.join(conditions)}
            ORDER BY created_at DESC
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
