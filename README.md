# StudyForge

StudyForge turns personal documents into structured courses and vocabulary practice. It is a local-first modular monolith with a FastAPI backend and React frontend.

Official repository: [github.com/maianh183/StudyForge](https://github.com/maianh183/StudyForge)

## Features in the foundation
- FastAPI health and provider settings/status API.
- SQLite persistence foundation.
- Mock, OpenAI-compatible, and Gemini-compatible provider adapters behind a common router.
- Responsive React navigation shell for all core learning areas.
- Secure document upload, pasted text, extraction, persistence, source references, preview, rename, retry, duplicate detection, and deletion for Phase 2 formats.

## Stack
Backend uses Python, FastAPI, Pydantic, SQLAlchemy, and Pytest. Frontend uses React, TypeScript, Vite, and React Router. SQLite is the default local database.

## Requirements
Python 3.11+ and Node.js 20+.

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

The backend defaults to `http://127.0.0.1:8000` and the frontend to the Vite development URL. API keys are backend-only and should be provided through environment variables. The mock provider works without keys.

## Commands

```powershell
Push-Location backend
pytest
alembic upgrade head
ruff check app tests
Pop-Location

Push-Location frontend
npm run typecheck
npm test
npm run lint
npm run build
Pop-Location
```

Database migrations are managed with Alembic. Run `alembic upgrade head` from `backend/` before starting the API. Use `alembic downgrade base` only for local development when intentionally reverting the schema. Application startup does not create or alter tables.

Frontend verification requires `npm run typecheck`, `npm test`, and `npm run build`. Vitest runs in a jsdom environment with React Testing Library.

## Document processing

Phase 2 supports text-based PDF, DOCX, TXT, XLSX, CSV, pasted text, and secondary PPTX extraction. Documents are validated server-side, stored under generated filenames, hashed for duplicate detection, parsed into ordered content blocks, and persisted with source references. XLSX supports multiple worksheets and cell coordinates. CSV supports UTF-8, UTF-8 BOM, quoted values, common delimiters, and explicit inconsistent-row warnings.

PDF table reconstruction, OCR, scanned documents, and PPTX table/image relationship reconstruction are reported as limitations. Uploaded macros, scripts, and embedded commands are never executed.

## Project structure

`backend/app` contains API, configuration, database, AI contracts/adapters/router, and models. `frontend/src` contains the app shell, routes, styles, and API client. Project requirements live in [PROJECT_CORE.md](PROJECT_CORE.md), active progress lives in [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md), and historical phase outcomes live in [PHASE_REPORTS.md](PHASE_REPORTS.md).

## Provider configuration
Set `AI_PRIMARY_PROVIDER` to `mock`, `openai`, or `gemini`. Configure `AI_FALLBACK_PROVIDERS` as a comma-separated ordered list. Set `AI_ALLOW_PAID_FALLBACK=true` only when the user has explicitly authorized paid fallback. `OPENAI_API_KEY` and `GEMINI_API_KEY` remain on the backend.

## Shared Quiz Engine

Run migrations before starting the API. Open **Practice**, load the labeled synthetic set or select a quiz, choose practice for immediate feedback or assessment for delayed disclosure, answer and submit. The server stores snapshots, answers and results. Use `/docs` for the question bank, definitions and session endpoints including retrieval and retakes.

The player supports single choice, exact-set multiple choice, true/false, short answer with alternatives, fill-in-the-blank and numerical questions with optional tolerance. Matching and ordering have backend contracts. Essay and code responses await manual review. No code runs. The local single-user app provides request-time deadlines, basic Markdown and provisional results. Full math rendering, a manual grading workflow and multi-user exam security are outside the current implementation.
