from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.history import router as history_router
from app.api.notes import router as notes_router
from app.api.outline import router as outline_router
from app.api.papers import router as paper_router
from app.api.repos import router as repo_router
from app.api.tasks import router as task_router
from app.api.tutor import router as tutor_router
from app.api.workspaces import router as workspace_router
from app.core.db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="MetaCode API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(history_router)
app.include_router(notes_router)
app.include_router(outline_router)
app.include_router(paper_router)
app.include_router(repo_router)
app.include_router(task_router)
app.include_router(tutor_router)
app.include_router(workspace_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "MetaCode API",
        "status": "ready",
        "docs": "/docs",
    }
