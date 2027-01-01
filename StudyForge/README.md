# StudyForge

StudyForge turns personal documents into structured courses and vocabulary practice. It is a local-first modular monolith with a FastAPI backend and React frontend.

Official repository: [github.com/maianh183/StudyForge](https://github.com/maianh183/StudyForge)

## Features in the foundation
- FastAPI health and provider settings/status API.
- SQLite persistence foundation.
- Mock, OpenAI-compatible, and Gemini-compatible provider adapters behind a common router.
- Responsive React navigation shell for all core learning areas.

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
cd backend; pytest
cd backend; alembic upgrade head
cd frontend; npm run typecheck
cd frontend; npm test
cd frontend; npm run build
```

Database migrations are managed with Alembic. Run `alembic upgrade head` from `backend/` before starting the API. Use `alembic downgrade base` only for local development when intentionally reverting the schema. Application startup does not create or alter tables.

Frontend verification requires `npm run typecheck`, `npm test`, and `npm run build`. Vitest runs in a jsdom environment with React Testing Library.

## Project structure

`backend/app` contains API, configuration, database, AI contracts/adapters/router, and models. `frontend/src` contains the app shell, routes, styles, and API client. Project requirements live in [PROJECT_CORE.md](PROJECT_CORE.md), active progress lives in [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md), and historical phase outcomes live in [PHASE_REPORTS.md](PHASE_REPORTS.md).

## Provider configuration
Set `AI_PRIMARY_PROVIDER` to `mock`, `openai`, or `gemini`. Configure `AI_FALLBACK_PROVIDERS` as a comma-separated ordered list. Set `AI_ALLOW_PAID_FALLBACK=true` only when the user has explicitly authorized paid fallback. `OPENAI_API_KEY` and `GEMINI_API_KEY` remain on the backend.
