# Environment Notes

## Shared Python environment

The MetaCode backend currently uses the shared virtual environment at:

```text
D:\python\gpugpugpu\.venv
```

Recommended interpreter:

```text
D:\python\gpugpugpu\.venv\Scripts\python.exe
```

Reason:

- the backend dependencies are installed there
- using the system `python` can fail if `uvicorn` or other packages are missing
- using one explicit interpreter avoids confusing multi-Python setups on Windows

## Backend dependencies

Defined in `backend/pyproject.toml`:

- `fastapi`
- `openai`
- `pydantic`
- `pypdf`
- `uvicorn[standard]`

Install or refresh them with:

```powershell
cd D:\python\gpugpugpu\metacode\backend
D:\python\gpugpugpu\.venv\Scripts\python.exe -m pip install -e .
```

## Frontend dependencies

Frontend dependencies are managed by `npm` in `frontend/package.json`.

Install them with:

```powershell
cd D:\python\gpugpugpu\metacode\frontend
npm install
```

## Recommended startup commands

### Backend

```powershell
cd D:\python\gpugpugpu\metacode\backend
D:\python\gpugpugpu\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend

```powershell
cd D:\python\gpugpugpu\metacode\frontend
npm run dev
```

## Notes for contributors

- If the frontend shows `Failed to fetch`, first verify that the backend is actually listening on `127.0.0.1:8000`.
- If Vite does not get `5173`, it may automatically move to `5175` or another free port.
- The frontend currently defaults to calling `http://127.0.0.1:8000` unless `VITE_API_BASE_URL` is overridden.
- LLM requests are optional at process startup; a broken UI fetch is usually a backend startup or port issue, not a Gemini issue.
