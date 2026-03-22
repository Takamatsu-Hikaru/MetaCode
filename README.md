# MetaCode

> Read the paper. Read the repo. Verify the understanding.

MetaCode is a learning workspace for understanding research papers and codebases together.
It is built for the moment where a paper explains the idea, a repo hides the flow, and a learner needs structure before detail.

**Status:** early prototype  
**Stack:** React + Vite, FastAPI, SQLite  
**Focus:** paper-to-code learning, code explanation, reading order, learning memory

## What It Does

MetaCode is designed around one learning loop:

1. import a paper and a repo
2. build a reading map
3. inspect concrete code spans
4. explain why a block exists in the larger flow
5. test understanding with follow-up questions and mini quizzes
6. retain notes and learning history over time

## Why It Exists

Reading ML systems is usually fragmented:

- papers describe intent but not implementation details
- repos expose implementation but hide the reading order
- explanations often summarize too early and do not reveal the real understanding gap
- learning history is usually lost between sessions

MetaCode tries to turn that into a structured workflow.

## Current Scope

The current version includes:

- FastAPI backend with SQLite persistence
- React + Vite frontend learning workspace
- local PDF import with `pypdf`
- local repo import and Python file indexing
- repo tree browsing and file content API
- reading outline generation from imported materials
- code span explanation with linked paper chunks
- note and history persistence
- mini quiz generation and answer checking
- one-click local startup scripts for Windows

## Quick Start

### Backend

```bash
cd backend
python -m pip install -e .
python -m uvicorn app.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend app:

```text
http://127.0.0.1:5173
```

## One-Click Startup on Windows

This repo includes:

- `start_metacode.bat`: launches backend and frontend in separate terminals
- `create_desktop_shortcut.ps1`: creates a desktop shortcut for the launcher

Create a desktop shortcut with:

```powershell
powershell -ExecutionPolicy Bypass -File .\create_desktop_shortcut.ps1
```

## Product Direction

The long-term direction is staged like this:

- `V1`: paper + repo import, outline, code-span explanation, notes, history
- `V2`: active questioning and better diagnosis of learning gaps
- `V3`: runtime understanding, trace capture, execution-aware explanation
- `V4`: visual understanding of tensor flow, shape changes, and execution structure

Core principle:

`teach structure first, then local code, then verify understanding`

## Configuration

The backend reads LLM settings from environment variables.

Relevant variables:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `OPENAI_BASE_URL`
- `OPENAI_TIMEOUT_SECONDS`

No secret values are stored in the repository.

## Repository Structure

```text
backend/
  app/
    api/
    core/
    schemas/
    services/
  data/
frontend/
  src/
README.md
RUN.md
ARCHITECTURE.md
DATA_MODEL.md
V1_ROADMAP.md
```

## Docs

- `RUN.md`: startup instructions
- `ARCHITECTURE.md`: architecture notes
- `DATA_MODEL.md`: data model notes
- `V1_ROADMAP.md`: staged roadmap

## Good Fit

This repo is currently strongest as:

- a product prototype
- a research learning tool demo
- a foundation for a paper-to-code learning assistant

## License

MIT
