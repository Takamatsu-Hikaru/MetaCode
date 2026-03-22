from __future__ import annotations

from fastapi import APIRouter

from app.schemas.common import MessageResponse


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=MessageResponse)
def healthcheck() -> MessageResponse:
    return MessageResponse(message="ok")
