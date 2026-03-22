from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.tasks import TaskRead
from app.services.task_service import get_task


router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("/{task_id}", response_model=TaskRead)
def read_task(task_id: str) -> TaskRead:
    try:
        task = get_task(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc
    return TaskRead(**task)
