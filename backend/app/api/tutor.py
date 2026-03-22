from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.quiz import (
    QuizCheckRequest,
    QuizCheckResponse,
    QuizGenerateRequest,
    QuizResponse,
)
from app.schemas.tutor import ExplainSelectionRequest, ExplainSelectionResponse
from app.services.quiz_service import check_quiz_answer, generate_quiz
from app.services.tutor_service import explain_code_selection


router = APIRouter(prefix="/api/tutor", tags=["tutor"])


@router.post("/explain-selection", response_model=ExplainSelectionResponse)
def explain_selection(payload: ExplainSelectionRequest) -> ExplainSelectionResponse:
    return ExplainSelectionResponse(
        **explain_code_selection(
            workspace_id=payload.workspace_id,
            repo_id=payload.repo_id,
            file_path=payload.file_path,
            start_line=payload.start_line,
            end_line=payload.end_line,
            user_question=payload.user_question,
        )
    )


@router.post("/generate-quiz", response_model=QuizResponse)
def generate_quiz_endpoint(payload: QuizGenerateRequest) -> QuizResponse:
    try:
        quiz = generate_quiz(payload.workspace_id, payload.explanation_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Explanation not found") from exc
    return QuizResponse(**quiz)


@router.post("/check-answer", response_model=QuizCheckResponse)
def check_answer_endpoint(payload: QuizCheckRequest) -> QuizCheckResponse:
    try:
        result = check_quiz_answer(payload.workspace_id, payload.quiz_id, payload.answer_text)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Quiz not found") from exc
    return QuizCheckResponse(**result)
