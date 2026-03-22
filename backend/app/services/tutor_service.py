from __future__ import annotations

import json
import re
from pathlib import Path
from uuid import uuid4

from app.core.db import get_connection
from app.services.history_service import create_event
from app.services.llm_service import generate_text, is_llm_available, parse_json_text
from app.services.paper_service import find_relevant_paper_chunks
from app.services.repo_service import find_enclosing_symbol, get_file_content, list_symbols_for_file
from app.services.task_service import utc_now


CONCEPT_TOKEN_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
CONCEPT_STOPWORDS = {
    "this",
    "that",
    "with",
    "from",
    "into",
    "line",
    "lines",
    "code",
    "file",
    "function",
    "class",
    "what",
    "when",
    "where",
    "which",
    "there",
    "their",
    "about",
    "why",
    "does",
    "here",
    "overall",
}


def explain_code_selection(
    *,
    workspace_id: str,
    repo_id: str,
    file_path: str,
    start_line: int,
    end_line: int,
    user_question: str | None,
) -> dict:
    file_payload = get_file_content(repo_id, file_path)
    lines = file_payload["content"].splitlines()
    max_line = len(lines)
    bounded_start = max(1, min(start_line, max_line))
    bounded_end = max(bounded_start, min(end_line, max_line))
    snippet = "\n".join(lines[bounded_start - 1 : bounded_end])
    symbol = find_enclosing_symbol(repo_id, file_path, bounded_start, bounded_end)
    file_symbols = list_symbols_for_file(repo_id, file_path)
    symbol_name = symbol["qualified_name"] if symbol else Path(file_path).name
    linked_paper_chunks = find_relevant_paper_chunks(
        workspace_id,
        query_fragments=[
            symbol_name,
            snippet,
            user_question or "",
            file_path,
        ],
        limit=3,
    )
    references = _build_references(file_path, symbol, linked_paper_chunks)
    concept_tags = _derive_concept_tags(
        symbol_name=symbol_name,
        user_question=user_question,
        snippet=snippet,
        linked_paper_chunks=linked_paper_chunks,
    )
    summary = _build_summary(symbol, bounded_start, bounded_end)
    detailed = _build_detailed_explanation(
        symbol=symbol,
        file_path=file_path,
        snippet=snippet,
        start_line=bounded_start,
        end_line=bounded_end,
        user_question=user_question,
        linked_paper_chunks=linked_paper_chunks,
        file_symbols=file_symbols,
    )
    suggested_questions = _default_suggested_questions(symbol_name, symbol, bounded_start, bounded_end)

    llm_result = _try_llm_explanation(
        file_path=file_path,
        start_line=bounded_start,
        end_line=bounded_end,
        snippet=snippet,
        symbol=symbol,
        linked_paper_chunks=linked_paper_chunks,
        user_question=user_question,
    )
    if llm_result is not None:
        summary = llm_result.get("summary") or summary
        detailed = llm_result.get("detailed_explanation") or detailed
        llm_questions = llm_result.get("suggested_questions")
        if isinstance(llm_questions, list) and llm_questions:
            suggested_questions = [str(item) for item in llm_questions[:3]]
        llm_concepts = llm_result.get("concept_tags")
        if isinstance(llm_concepts, list) and llm_concepts:
            concept_tags = [str(item).strip().lower() for item in llm_concepts if str(item).strip()][:8]

    record = {
        "id": f"expl_{uuid4().hex}",
        "workspace_id": workspace_id,
        "selection_kind": "code_span",
        "selection_ref_json": json.dumps(
            {
                "repo_id": repo_id,
                "file_path": file_path,
                "start_line": bounded_start,
                "end_line": bounded_end,
            }
        ),
        "user_question": user_question,
        "summary": summary,
        "detailed_explanation": detailed,
        "reference_json": json.dumps(references),
        "suggested_questions_json": json.dumps(suggested_questions),
        "created_at": utc_now(),
    }

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO explanations (
                id, workspace_id, selection_kind, selection_ref_json, user_question,
                summary, detailed_explanation, reference_json, suggested_questions_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"],
                record["workspace_id"],
                record["selection_kind"],
                record["selection_ref_json"],
                record["user_question"],
                record["summary"],
                record["detailed_explanation"],
                record["reference_json"],
                record["suggested_questions_json"],
                record["created_at"],
            ),
        )
    create_event(
        workspace_id=workspace_id,
        event_type="selection_explained",
        actor="assistant",
        symbol_id=symbol["id"] if symbol else None,
        concept_tags=concept_tags,
        payload={
            "explanation_id": record["id"],
            "repo_id": repo_id,
            "file_path": file_path,
            "start_line": bounded_start,
            "end_line": bounded_end,
            "symbol_id": symbol["id"] if symbol else None,
            "user_question": user_question,
        },
    )

    return {
        "explanation_id": record["id"],
        "summary": summary,
        "detailed_explanation": detailed,
        "references": references,
        "linked_paper_chunks": [
            {
                "id": chunk["id"],
                "paper_id": chunk["paper_id"],
                "page": chunk["page"],
                "text_preview": _preview_text(chunk["text"]),
            }
            for chunk in linked_paper_chunks
        ],
        "code_location": {
            "repo_id": repo_id,
            "file_path": file_path,
            "start_line": bounded_start,
            "end_line": bounded_end,
            "symbol_id": symbol["id"] if symbol else None,
        },
        "suggested_questions": suggested_questions,
    }


def _build_summary(symbol: dict | None, start_line: int, end_line: int) -> str:
    if symbol is None:
        return f"This span covers lines {start_line}-{end_line} and should be read as local file logic before mapping it to a larger symbol."
    return (
        f"This span sits inside {symbol['kind']} '{symbol['qualified_name'] or symbol['name']}' "
        f"and most likely contributes a local step in that symbol's control flow."
    )


def _build_detailed_explanation(
    *,
    symbol: dict | None,
    file_path: str,
    snippet: str,
    start_line: int,
    end_line: int,
    user_question: str | None,
    linked_paper_chunks: list[dict],
    file_symbols: list[dict],
) -> str:
    line_count = max(1, end_line - start_line + 1)
    construct_hints: list[str] = []
    lowered = snippet.lower()
    if "for " in snippet:
        construct_hints.append("a loop, so values may be accumulated or transformed repeatedly")
    if "if " in snippet:
        construct_hints.append("branching, so behavior depends on runtime conditions")
    if "return " in snippet:
        construct_hints.append("a return path, so this block shapes what later callers receive")
    if "torch." in lowered or "nn." in lowered:
        construct_hints.append("PyTorch-specific operations, which often hide shape assumptions")
    if "reshape" in lowered or "view(" in lowered or "permute" in lowered:
        construct_hints.append("tensor layout changes, which are common shape-gap failure points")

    hint_text = ", ".join(construct_hints) if construct_hints else "plain local transformation logic"
    question_text = (
        f" The user's question was: {user_question.strip()}"
        if user_question and user_question.strip()
        else ""
    )
    owner = (
        f"It belongs to {symbol['qualified_name'] or symbol['name']}, so you should read it in the context of that enclosing {symbol['kind']}."
        if symbol
        else "It is not enclosed by an indexed top-level symbol, so it should be read against the surrounding file."
    )
    structural_role = _describe_structural_role(symbol, start_line, end_line)
    neighbor_context = _describe_neighbor_context(file_symbols, symbol)
    paper_anchor = ""
    if linked_paper_chunks:
        chunk = linked_paper_chunks[0]
        paper_anchor = (
            f" The closest imported paper context currently comes from page {chunk['page']}: "
            f"'{_preview_text(chunk['text'])}'."
        )
    return (
        f"Read lines {start_line}-{end_line} in {file_path} as {line_count} lines of {hint_text}. "
        f"{owner} {structural_role} {neighbor_context} Focus on the inputs already available before this span, "
        f"the local transformation performed here, and the value or side effect passed downstream."
        f"{paper_anchor}{question_text}"
    )


def _preview_text(text: str, limit: int = 220) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return f"{compact[: limit - 3]}..."


def _describe_structural_role(symbol: dict | None, start_line: int, end_line: int) -> str:
    if symbol is None:
        return "Treat it as file-level glue code until a stronger symbol mapping exists."
    symbol_span = max(1, symbol["end_line"] - symbol["start_line"] + 1)
    relative_start = start_line - symbol["start_line"]
    relative_end = end_line - symbol["start_line"]
    if relative_start <= 2:
        return (
            f"This selection is near the start of the enclosing {symbol['kind']}, so it probably sets up inputs, guards, "
            "or helper state for what follows."
        )
    if relative_end >= symbol_span - 3:
        return (
            f"This selection is near the end of the enclosing {symbol['kind']}, so it likely prepares the final return value "
            "or the last state update before control leaves the symbol."
        )
    return (
        f"This selection sits in the middle of the enclosing {symbol['kind']}, so it should be read as one internal step in a longer transformation."
    )


def _describe_neighbor_context(file_symbols: list[dict], symbol: dict | None) -> str:
    if symbol is None:
        return ""
    ordered = [item for item in file_symbols if item["parent_symbol_id"] == symbol["parent_symbol_id"]]
    ordered.sort(key=lambda item: (item["start_line"], item["end_line"]))
    for index, item in enumerate(ordered):
        if item["id"] != symbol["id"]:
            continue
        previous_name = ordered[index - 1]["qualified_name"] if index > 0 else None
        next_name = ordered[index + 1]["qualified_name"] if index + 1 < len(ordered) else None
        if previous_name and next_name:
            return f"In this file it is bracketed by {previous_name} before it and {next_name} after it."
        if previous_name:
            return f"In this file it comes after {previous_name}, so compare what state that earlier symbol prepares."
        if next_name:
            return f"In this file it is followed by {next_name}, so watch what downstream step consumes its outputs."
        return "It is the only indexed symbol at this nesting level in the file."
    return ""


def _position_question(symbol: dict | None, start_line: int, end_line: int) -> str:
    if symbol is None:
        return "Why does this file-level block need to happen at this point rather than earlier or later?"
    if start_line <= symbol["start_line"] + 2:
        return "What setup or invariant is this span establishing for the rest of the enclosing symbol?"
    if end_line >= symbol["end_line"] - 2:
        return "How does this span shape the final output that the enclosing symbol returns?"
    return "Why is this internal step placed here in the middle of the enclosing symbol's flow?"


def _build_references(file_path: str, symbol: dict | None, linked_paper_chunks: list[dict]) -> list[dict]:
    references = [{"kind": "code_file", "id": file_path}]
    if symbol:
        references.append({"kind": "code_symbol", "id": symbol["id"]})
    for chunk in linked_paper_chunks:
        references.append({"kind": "paper_chunk", "id": chunk["id"]})
    return references


def _default_suggested_questions(
    symbol_name: str,
    symbol: dict | None,
    start_line: int,
    end_line: int,
) -> list[str]:
    return [
        f"What input shape or data structure should enter {symbol_name} here?",
        _position_question(symbol, start_line, end_line),
        "Which later function or branch consumes the value produced in this span?",
    ]


def _try_llm_explanation(
    *,
    file_path: str,
    start_line: int,
    end_line: int,
    snippet: str,
    symbol: dict | None,
    linked_paper_chunks: list[dict],
    user_question: str | None,
) -> dict | None:
    if not is_llm_available():
        return None
    paper_context = "\n\n".join(
        f"Page {chunk['page']}: {chunk['text'][:400]}"
        for chunk in linked_paper_chunks[:2]
    )
    prompt = f"""
You are explaining a code selection inside a machine learning codebase.

Return strict JSON with keys:
- summary: short string
- detailed_explanation: short paragraph
- suggested_questions: array of 3 strings
- concept_tags: array of up to 6 lowercase tags

Selection:
- file: {file_path}
- lines: {start_line}-{end_line}
- enclosing_symbol: {symbol['qualified_name'] if symbol else 'none'}
- user_question: {user_question or 'none'}

Code snippet:
{snippet}

Paper context:
{paper_context or 'none'}
""".strip()
    instructions = (
        "Explain code for learning. Be concrete about local role, upstream inputs, downstream effect, "
        "and connect to paper intent only when the provided paper context supports it."
    )
    try:
        raw = generate_text(instructions=instructions, prompt=prompt)
        return parse_json_text(raw)
    except Exception:
        return None


def _derive_concept_tags(
    *,
    symbol_name: str,
    user_question: str | None,
    snippet: str,
    linked_paper_chunks: list[dict],
) -> list[str]:
    candidates = [symbol_name, user_question or "", snippet]
    if linked_paper_chunks:
        candidates.append(linked_paper_chunks[0]["text"])
    seen: set[str] = set()
    tags: list[str] = []
    for candidate in candidates:
        for token in CONCEPT_TOKEN_PATTERN.findall(candidate):
            lowered = token.lower()
            if lowered in CONCEPT_STOPWORDS or lowered in seen:
                continue
            seen.add(lowered)
            tags.append(lowered)
            if len(tags) >= 8:
                return tags
    return tags
