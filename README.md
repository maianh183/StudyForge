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
python -m alembic upgrade head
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

Frontend verification requires `npm run typecheck`, `npm run lint`, `npm test`, and `npm run build`. Vitest runs in a jsdom environment with React Testing Library.

## Document processing

Phase 2 supports text-based PDF, DOCX, TXT, XLSX, CSV, pasted text, and secondary PPTX extraction. Documents are validated server-side, stored under generated filenames, hashed for duplicate detection, parsed into ordered content blocks, and persisted with source references. XLSX supports multiple worksheets and cell coordinates. CSV supports UTF-8, UTF-8 BOM, quoted values, common delimiters, and explicit inconsistent-row warnings.

Ruled text PDF tables preserve page and cell positions. Borderless, ambiguous, merged and scanned tables require manual checking. OCR and advanced PPTX table/image relationships remain unsupported. Uploaded macros, scripts, and embedded commands are never executed.

## Project structure

`backend/app` contains API, configuration, database, AI contracts/adapters/router, and models. `frontend/src` contains the app shell, routes, styles, and API client. Project requirements live in [PROJECT_CORE.md](PROJECT_CORE.md), active progress lives in [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md), and historical phase outcomes live in [PHASE_REPORTS.md](PHASE_REPORTS.md).

## Provider configuration
Set `AI_PRIMARY_PROVIDER` to `mock`, `openai`, or `gemini`. Configure `AI_FALLBACK_PROVIDERS` as a comma-separated ordered list. Set `AI_ALLOW_PAID_FALLBACK=true` only when the user has explicitly authorized paid fallback. `OPENAI_API_KEY` and `GEMINI_API_KEY` remain on the backend.


## Shared Quiz Engine

Run migrations before starting the API. Open **Practice**, load the labeled synthetic set or select a quiz, choose practice for immediate feedback or assessment for delayed disclosure, answer and submit. The server stores snapshots, answers and results. Use `/docs` for the question bank, definitions and session endpoints including retrieval and retakes.

The player supports single choice, exact-set multiple choice, true/false, short answer with alternatives, fill-in-the-blank and numerical questions with optional tolerance. Matching and ordering have backend contracts. Essay and code responses await manual review. No code runs. The local single-user app provides request-time deadlines, basic Markdown and provisional results. Full math rendering, a manual grading workflow and multi-user exam security are outside the current implementation.

## Vocabulary Learning

Phase 4 is approved and merged through [PR #2](https://github.com/maianh183/StudyForge/pull/2).

Upgrade the local database from `backend/` with `python -m alembic upgrade head` (revision `0005_vocabulary`). Restart the API and frontend. No AI keys are needed.

1. In **Vocabulary**, choose **New collection** to enter words manually or **Import vocabulary** to select a processed document, upload XLSX, CSV, DOCX, text PDF or TXT, or paste delimited rows. For example, paste the following CSV.

   ```csv
   Word,Reading,Meaning,Lesson
   学校,がっこう,Trường học,1
   猫,ねこ,Con mèo|Mèo,1
   ```

2. Select a sheet or table and header row, or choose **No header**. The header and preceding rows are excluded. Check each suggested column or choose **Ignore**. Preview entries, fix errors and select the rows to keep. Use a vertical bar between multiple readings, meanings or tags. For pasted rows prefer tabs or commas between columns. A word and at least one reading or meaning are required. Exact duplicate rows and missing values are flagged and start unchecked.
3. Open the collection to search, filter by lesson, edit details or choose individual entries. Empty selection includes the entire collection. Choose lessons separately under **Practice settings**. Select one or more of Word → Reading, Word → Meaning, Reading → Word and Meaning → Word. Check the eligible count, choose typing, multiple choice or mixed, set order and feedback, then start.
4. Choice answers save immediately. For typing, choose **Save answer**, navigate or submit to save. Keep the player URL to restore saved answers after a reload or restart. Confirm submission to see results and source details. Unsaved text is local to the page. Return to Vocabulary to inspect direction-specific accuracy or choose **Review incorrect**. Review filters include any prior error, errors in the last seven days and accuracy below 75% after at least one graded answer.
5. Word, reading, meaning and entry-language changes start a fresh mastery record for that entry. Notes and lesson edits retain attempts. Collection changes retire prior definitions. Generate fresh practice if an old retake is unavailable. Saved sessions and results remain available by URL, including after source deletion. Deleting a collection does not purge historical quiz content.

### Import and grading limits

- Split large sources into tables of at most 500 rows including headers, 100 columns and 20,000 cells. Import handles up to 50 tables in the first 2,000 blocks. Collections and quiz banks hold up to 500 entries and 500 questions respectively. Use filters for larger candidate pools.
- Ruled text PDFs are imported one table per page selection, with the first row available as a header candidate. Check the preview against the source. Borderless or ambiguous layouts can be pasted as tabular text. Existing pre-upgrade PDF blocks are not automatically reprocessed. Plain text expects one record per line. A vertical bar used as a column delimiter cannot also separate alternatives in that row.
- Typed answers use NFC, collapsed whitespace and optional case sensitivity. Accents and script differences matter. Only alternatives known to the collection are accepted. Reverse prompts use the first reading or meaning. Single-answer choices use up to four real labels and fall back to typing when no safe alternative exists.
- See the local FastAPI `/docs` for `/api/vocabulary` import, collections, mastery, eligibility and quiz creation. Quiz execution uses `/api/quiz`. This is single-user local software.
