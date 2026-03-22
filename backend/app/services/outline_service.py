from __future__ import annotations

import json
from uuid import uuid4

from app.core.db import get_connection
from app.services.paper_service import list_paper_chunks, list_paper_sections, list_papers
from app.services.repo_service import list_repos, top_symbols_for_repo
from app.services.task_service import utc_now


def build_outline(workspace_id: str) -> list[dict]:
    papers = list_papers(workspace_id)
    repos = list_repos(workspace_id)
    now = utc_now()
    nodes: list[dict] = []

    with get_connection() as connection:
        connection.execute("DELETE FROM outline_nodes WHERE workspace_id = ?", (workspace_id,))

        order_index = 0
        if papers:
            paper = papers[0]
            paper_sections = [section for section in list_paper_sections(workspace_id) if section["paper_id"] == paper["id"]]
            paper_chunks = [chunk for chunk in list_paper_chunks(workspace_id) if chunk["paper_id"] == paper["id"]]
            nodes.append(
                _create_outline_node(
                    connection=connection,
                    workspace_id=workspace_id,
                    parent_id=None,
                    node_type="phase",
                    title="Paper First Pass",
                    summary=f"Start with the paper '{paper['title']}' to anchor the repo in model intent.",
                    order_index=order_index,
                    reference={"kind": "paper", "id": paper["id"]},
                    created_at=now,
                )
            )
            paper_phase_id = nodes[-1]["id"]
            order_index += 1
            for section in paper_sections[:3]:
                section_title = section["title"] or f"Section on page {section['page_start'] or '?'}"
                nodes.append(
                    _create_outline_node(
                        connection=connection,
                        workspace_id=workspace_id,
                        parent_id=paper_phase_id,
                        node_type="paper_section",
                        title=section_title,
                        summary=f"Use this section as paper context before mapping symbols back to implementation.",
                        order_index=order_index,
                        reference={"kind": "paper_section", "id": section["id"]},
                        created_at=now,
                    )
                )
                order_index += 1
            if paper_chunks:
                first_chunk = paper_chunks[0]["text"][:180]
                nodes.append(
                    _create_outline_node(
                        connection=connection,
                        workspace_id=workspace_id,
                        parent_id=paper_phase_id,
                        node_type="paper_section",
                        title="Paper chunk anchor",
                        summary=first_chunk,
                        order_index=order_index,
                        reference={"kind": "paper_chunk", "id": paper_chunks[0]["id"]},
                        created_at=now,
                    )
                )
                order_index += 1

        for repo in repos:
            nodes.append(
                _create_outline_node(
                    connection=connection,
                    workspace_id=workspace_id,
                    parent_id=None,
                    node_type="phase",
                    title=f"Repo Map: {repo['name']}",
                    summary="Locate the training entrypoints and the top-level modules before reading details.",
                    order_index=order_index,
                    reference={"kind": "repo", "id": repo["id"]},
                    created_at=now,
                )
            )
            repo_phase_id = nodes[-1]["id"]
            order_index += 1
            for symbol in top_symbols_for_repo(repo["id"], limit=6):
                nodes.append(
                    _create_outline_node(
                        connection=connection,
                        workspace_id=workspace_id,
                        parent_id=repo_phase_id,
                        node_type="code_symbol",
                        title=symbol["qualified_name"] or symbol["name"],
                        summary=f"Read {symbol['kind']} in {symbol['file_path']} first to understand the repo backbone.",
                        order_index=order_index,
                        reference={"kind": "code_symbol", "id": symbol["id"]},
                        created_at=now,
                    )
                )
                order_index += 1

        if not nodes:
            nodes.append(
                _create_outline_node(
                    connection=connection,
                    workspace_id=workspace_id,
                    parent_id=None,
                    node_type="phase",
                    title="Import materials first",
                    summary="V1 needs at least one paper or one repo before a reading outline can be built.",
                    order_index=0,
                    reference={"kind": "workspace", "id": workspace_id},
                    created_at=now,
                )
            )

    return nodes


def _create_outline_node(
    *,
    connection,
    workspace_id: str,
    parent_id: str | None,
    node_type: str,
    title: str,
    summary: str,
    order_index: int,
    reference: dict,
    created_at: str,
) -> dict:
    node = {
        "id": f"outline_{uuid4().hex}",
        "workspace_id": workspace_id,
        "parent_id": parent_id,
        "node_type": node_type,
        "title": title,
        "summary": summary,
        "order_index": order_index,
        "reference_json": json.dumps(reference),
        "created_at": created_at,
    }
    connection.execute(
        """
        INSERT INTO outline_nodes (
            id, workspace_id, parent_id, node_type, title, summary,
            order_index, reference_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            node["id"],
            node["workspace_id"],
            node["parent_id"],
            node["node_type"],
            node["title"],
            node["summary"],
            node["order_index"],
            node["reference_json"],
            node["created_at"],
        ),
    )
    return node


def list_outline_nodes(workspace_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM outline_nodes WHERE workspace_id = ? ORDER BY order_index ASC",
            (workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]
