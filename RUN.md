# Run MetaCode

## Recommended Python environment

MetaCode backend should be run with the shared project virtual environment:

```text
D:\python\gpugpugpu\.venv\Scripts\python.exe
```

Do not rely on the system `python` command unless it already resolves to that environment.

## Backend

```powershell
cd backend
D:\python\gpugpugpu\.venv\Scripts\python.exe -m pip install -e .
D:\python\gpugpugpu\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

API will be available at `http://127.0.0.1:8000`.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend will be available at the Vite port shown in the terminal. Default is `http://127.0.0.1:5173`, but Vite may switch to another port such as `5175` if the default port is occupied.

## One-click startup

Double-click:

```text
start_metacode.bat
```

This launcher always uses `D:\python\gpugpugpu\.venv\Scripts\python.exe` for the backend.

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
