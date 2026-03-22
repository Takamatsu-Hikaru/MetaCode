from __future__ import annotations

import json
import re
from uuid import uuid4

from app.core.db import get_connection
from app.services.history_service import create_event
from app.services.llm_service import generate_text, is_llm_available, parse_json_text
from app.services.task_service import utc_now


WORD_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
STOPWORDS = {
    "this",
    "that",
    "with",
    "from",
    "into",
    "what",
    "which",
    "where",
    "when",
    "there",
    "their",
    "about",
    "should",
    "would",
    "could",
    "because",
    "then",
    "than",
}


def generate_quiz(workspace_id: str, explanation_id: str) -> dict:
    explanation = _get_explanation(explanation_id)
    references = json.loads(explanation["reference_json"])
    suggested_questions = json.loads(explanation["suggested_questions_json"])
    selection = json.loads(explanation["selection_ref_json"])
    symbol_id = _extract_symbol_id(references)
    concept_tags = _derive_concepts(
        explanation["summary"],
        explanation["detailed_explanation"],
        " ".join(suggested_questions),
    )
    prompt = suggested_questions[0] if suggested_questions else (
        f"Explain why lines {selection['start_line']}-{selection['end_line']} matter in the control flow."
    )
    expected = {
        "keywords": concept_tags[:6],
        "selection": selection,
        "summary": explanation["summary"],
    }
    llm_quiz = _try_llm_generate_quiz(explanation, prompt, concept_tags)
    if llm_quiz is not None:
        prompt = llm_quiz.get("prompt") or prompt
        llm_hints = llm_quiz.get("hints")
        if isinstance(llm_hints, list) and llm_hints:
            hints = [str(item) for item in llm_hints[:3]]
        else:
            hints = _default_hints()
        llm_expected = llm_quiz.get("expected_keywords")
        if isinstance(llm_expected, list) and llm_expected:
            expected["keywords"] = [str(item).strip().lower() for item in llm_expected[:6]]
    else:
        hints = _default_hints()
    quiz = {
        "id": f"quiz_{uuid4().hex}",
        "workspace_id": workspace_id,
        "explanation_id": explanation_id,
        "quiz_type": "open_question",
        "prompt": prompt,
        "expected_answer_json": json.dumps(expected),
        "symbol_id": symbol_id,
        "concept_tags_json": json.dumps(concept_tags),
        "created_at": utc_now(),
    }
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO quizzes (
                id, workspace_id, explanation_id, quiz_type, prompt, expected_answer_json,
                symbol_id, concept_tags_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                quiz["id"],
                quiz["workspace_id"],
                quiz["explanation_id"],
                quiz["quiz_type"],
                quiz["prompt"],
                quiz["expected_answer_json"],
                quiz["symbol_id"],
                quiz["concept_tags_json"],
                quiz["created_at"],
            ),
        )
    create_event(
        workspace_id=workspace_id,
        event_type="quiz_generated",
        actor="assistant",
        symbol_id=symbol_id,
        concept_tags=concept_tags,
        payload={"quiz_id": quiz["id"], "explanation_id": explanation_id},
    )
    return {
        "quiz_id": quiz["id"],
        "quiz_type": quiz["quiz_type"],
        "prompt": quiz["prompt"],
        "hints": hints,
    }


def check_quiz_answer(workspace_id: str, quiz_id: str, answer_text: str) -> dict:
    quiz = _get_quiz(quiz_id)
    expected = json.loads(quiz["expected_answer_json"])
    keywords = expected.get("keywords", [])
    answer_terms = set(_keywords(answer_text))
    hits = [keyword for keyword in keywords if keyword in answer_terms]
    base_score = len(hits) / max(1, len(keywords))
    length_bonus = 0.15 if len(answer_text.split()) >= 12 else 0.0
    score = min(1.0, round(base_score + length_bonus, 2))
    feedback = _build_feedback(hits, keywords, score)
    llm_feedback = _try_llm_check_answer(quiz, answer_text)
    if llm_feedback is not None:
        score = llm_feedback.get("score", score)
        feedback = llm_feedback.get("feedback", feedback)
    attempt = {
        "id": f"attempt_{uuid4().hex}",
        "quiz_id": quiz_id,
        "workspace_id": workspace_id,
        "answer_text": answer_text,
        "score": score,
        "feedback": feedback,
        "created_at": utc_now(),
    }
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO quiz_attempts (
                id, quiz_id, workspace_id, answer_text, score, feedback, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                attempt["id"],
                attempt["quiz_id"],
                attempt["workspace_id"],
                attempt["answer_text"],
                attempt["score"],
                attempt["feedback"],
                attempt["created_at"],
            ),
        )
    create_event(
        workspace_id=workspace_id,
        event_type="quiz_answered",
        actor="user",
        symbol_id=quiz["symbol_id"],
        concept_tags=json.loads(quiz["concept_tags_json"]),
        payload={
            "quiz_id": quiz_id,
            "attempt_id": attempt["id"],
            "score": score,
        },
    )
    return {
        "attempt_id": attempt["id"],
        "score": score,
        "feedback": feedback,
    }


def _get_explanation(explanation_id: str) -> dict:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM explanations WHERE id = ?",
            (explanation_id,),
        ).fetchone()
    if row is None:
        raise KeyError(explanation_id)
    return dict(row)


def _get_quiz(quiz_id: str) -> dict:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM quizzes WHERE id = ?",
            (quiz_id,),
        ).fetchone()
    if row is None:
        raise KeyError(quiz_id)
    return dict(row)


def _extract_symbol_id(references: list[dict]) -> str | None:
    for reference in references:
        if reference.get("kind") == "code_symbol":
            return reference.get("id")
    return None


def _derive_concepts(*texts: str) -> list[str]:
    seen: set[str] = set()
    concepts: list[str] = []
    for text in texts:
        for token in WORD_PATTERN.findall(text):
            lowered = token.lower()
            if lowered in STOPWORDS or lowered in seen:
                continue
            seen.add(lowered)
            concepts.append(lowered)
            if len(concepts) >= 8:
                return concepts
    return concepts


def _keywords(text: str) -> list[str]:
    return [
        token.lower()
        for token in WORD_PATTERN.findall(text)
        if token.lower() not in STOPWORDS
    ]


def _build_feedback(hits: list[str], keywords: list[str], score: float) -> str:
    if score >= 0.8:
        return (
            "Your answer covered most of the expected ideas. "
            f"You explicitly touched: {', '.join(hits[:5]) or 'the main control-flow role'}."
        )
    if score >= 0.45:
        missing = [keyword for keyword in keywords if keyword not in hits][:4]
        return (
            "Your answer has part of the picture, but it still misses some of the intended links. "
            f"Try adding: {', '.join(missing) or 'the upstream/downstream relationship'}."
        )
    return (
        "The answer is still too shallow or off-target. "
        "Name the enclosing symbol, the local transformation in this span, and the downstream effect."
    )


def _default_hints() -> list[str]:
    return [
        "Name the local role of the selected span in the enclosing symbol.",
        "Mention what input/state it depends on and what downstream step it affects.",
        "If paper context exists, connect the code span back to that paper idea.",
    ]


def _try_llm_generate_quiz(explanation: dict, prompt: str, concept_tags: list[str]) -> dict | None:
    if not is_llm_available():
        return None
    raw_prompt = f"""
Return strict JSON with keys:
- prompt: string
- hints: array of 3 strings
- expected_keywords: array of up to 6 lowercase tokens

Base explanation summary:
{explanation['summary']}

Base explanation details:
{explanation['detailed_explanation']}

Suggested starter prompt:
{prompt}

Current concepts:
{', '.join(concept_tags)}
""".strip()
    try:
        raw = generate_text(
            instructions="Generate one short but diagnostic learning quiz for a code-reading student.",
            prompt=raw_prompt,
        )
        return parse_json_text(raw)
    except Exception:
        return None


def _try_llm_check_answer(quiz: dict, answer_text: str) -> dict | None:
    if not is_llm_available():
        return None
    prompt = f"""
Return strict JSON with keys:
- score: number between 0 and 1
- feedback: short string

Quiz prompt:
{quiz['prompt']}

Expected answer data:
{quiz['expected_answer_json']}

User answer:
{answer_text}
""".strip()
    try:
        raw = generate_text(
            instructions="Grade a short learning answer for code understanding. Be concise and fair.",
            prompt=prompt,
        )
        parsed = parse_json_text(raw)
        parsed["score"] = float(parsed["score"])
        return parsed
    except Exception:
        return None
