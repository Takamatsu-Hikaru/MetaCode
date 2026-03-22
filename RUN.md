# Run MetaCode

## Backend

```bash
cd backend
python -m pip install -e .
uvicorn app.main:app --reload
```

API will be available at `http://127.0.0.1:8000`.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend will be available at `http://127.0.0.1:5173`.

## Current scope

This scaffold currently supports:

- API healthcheck
- workspace creation and listing
- local PDF import with `pypdf` text extraction
- local repo import and Python file indexing
- repo tree browsing and file content API
- outline generation from imported materials
- first-pass code-span explanation API with linked paper chunks
- basic learning workspace UI with repo browser and explanation panel

Next implementation slice:

- richer explanation grounded in symbols and paper chunks
- note/history persistence in the UI
- concept extraction and explicit concept links
- line-click selection instead of manual start/end inputs
