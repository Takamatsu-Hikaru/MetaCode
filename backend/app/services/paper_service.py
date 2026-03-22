from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from pypdf import PdfReader

from app.core.db import get_connection
from app.services.task_service import utc_now


TOKEN_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
STOPWORDS = {
    "the",
    "and",
    "for",
    "that",
    "with",
    "this",
    "from",
    "into",
    "are",
    "was",
    "were",
    "have",
    "has",
    "had",
    "then",
    "than",
    "using",
    "use",
    "our",
    "their",
    "your",
    "about",
    "what",
    "which",
    "when",
    "where",
    "will",
    "would",
    "should",
    "there",
    "here",
    "also",
    "each",
    "such",
    "these",
    "those",
}


def list_papers(workspace_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM papers WHERE workspace_id = ? ORDER BY created_at DESC",
            (workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def list_paper_sections(workspace_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT ps.*
            FROM paper_sections ps
            JOIN papers p ON p.id = ps.paper_id
            WHERE p.workspace_id = ?
            ORDER BY ps.order_index ASC
            """,
            (workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def list_paper_chunks(workspace_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT pc.*
            FROM paper_chunks pc
            JOIN papers p ON p.id = pc.paper_id
            WHERE p.workspace_id = ?
            ORDER BY pc.page ASC, pc.chunk_index ASC
            """,
            (workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def parse_pdf_into_chunks(paper_id: str, file_path: str) -> dict:
    reader = PdfReader(file_path)
    page_count = len(reader.pages)
    chunks: list[dict] = []
    now = utc_now()
    root_section_id = f"section_{uuid4().hex}"

    with get_connection() as connection:
        connection.execute("DELETE FROM paper_chunks WHERE paper_id = ?", (paper_id,))
        connection.execute("DELETE FROM paper_sections WHERE paper_id = ?", (paper_id,))
        connection.execute(
            """
            INSERT INTO paper_sections (
                id, paper_id, parent_id, title, level, page_start, page_end, order_index
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (root_section_id, paper_id, None, "Document Overview", 1, 1, page_count, 0),
        )

        chunk_index = 0
        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").replace("\x00", " ").strip()
            if not text:
                continue
            paragraphs = _split_into_paragraphs(text)
            for paragraph in paragraphs:
                if not paragraph.strip():
                    continue
                chunk = {
                    "id": f"chunk_{uuid4().hex}",
                    "paper_id": paper_id,
                    "section_id": root_section_id,
                    "page": page_number,
                    "chunk_index": chunk_index,
                    "text": paragraph,
                    "char_start": None,
                    "char_end": None,
                    "token_count": len(paragraph.split()),
                }
                chunks.append(chunk)
                connection.execute(
                    """
                    INSERT INTO paper_chunks (
                        id, paper_id, section_id, page, chunk_index, text,
                        char_start, char_end, token_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chunk["id"],
                        chunk["paper_id"],
                        chunk["section_id"],
                        chunk["page"],
                        chunk["chunk_index"],
                        chunk["text"],
                        chunk["char_start"],
                        chunk["char_end"],
                        chunk["token_count"],
                    ),
                )
                chunk_index += 1

        connection.execute(
            """
            UPDATE papers
            SET status = ?, parser = ?, page_count = ?, updated_at = ?
            WHERE id = ?
            """,
            ("indexed", "pypdf", page_count, now, paper_id),
        )

    return {
        "paper_id": paper_id,
        "page_count": page_count,
        "chunk_count": len(chunks),
        "section_count": 1,
    }


def find_relevant_paper_chunks(
    workspace_id: str,
    *,
    query_fragments: Iterable[str],
    limit: int = 3,
) -> list[dict]:
    rows = list_paper_chunks(workspace_id)
    if not rows:
        return []

    query_terms = _extract_keywords(" ".join(fragment for fragment in query_fragments if fragment))
    if not query_terms:
        return rows[:limit]

    scored: list[tuple[int, dict]] = []
    for row in rows:
        chunk_terms = Counter(_extract_keywords(row["text"]))
        overlap_score = sum(chunk_terms.get(term, 0) for term in query_terms)
        if overlap_score > 0:
            scored.append((overlap_score, row))

    scored.sort(key=lambda item: (-item[0], item[1]["page"], item[1]["chunk_index"]))
    if scored:
        return [row for _, row in scored[:limit]]
    return rows[:limit]


def _split_into_paragraphs(text: str) -> list[str]:
    normalized = text.replace("\r", "\n")
    raw_parts = re.split(r"\n\s*\n", normalized)
    parts: list[str] = []
    for raw_part in raw_parts:
        flattened = re.sub(r"\s+", " ", raw_part).strip()
        if flattened:
            parts.append(flattened)
    if parts:
        return parts
    fallback = re.sub(r"\s+", " ", normalized).strip()
    return [fallback] if fallback else []


def _extract_keywords(text: str) -> list[str]:
    return [
        token.lower()
        for token in TOKEN_PATTERN.findall(text)
        if token.lower() not in STOPWORDS
    ]
