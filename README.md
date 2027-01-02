# StudyForge

StudyForge turns personal documents into structured courses and vocabulary practice. It is a local-first modular monolith with a FastAPI backend and React frontend.

Official repository: [github.com/maianh183/StudyForge](https://github.com/maianh183/StudyForge)

## Features
- FastAPI health and provider settings/status API.
- SQLite with versioned migrations, resumable quizzes, vocabulary mastery and course learning.
- Local MockProvider plus configurable OpenAI and Gemini adapters. Live connectivity is unverified.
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
python -m pip install -r requirements.txt ruff
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m alembic upgrade head
uvicorn app.main:app --reload
```

In another terminal:

```powershell
cd frontend
npm ci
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

The player supports single choice, exact-set multiple choice, true/false, short answer with alternatives, fill-in-the-blank and numerical questions with optional tolerance. Matching and ordering have backend contracts. Essay and code responses await manual review. No code runs. The local single-user app provides request-time deadlines, Markdown, KaTeX, provisional results and manual grading. Use it only in a trusted local workspace. There is no user isolation or multi-user exam security.

## Vocabulary Learning

Phase 4 is approved and merged through [PR #2](https://github.com/maianh183/StudyForge/pull/2).

Upgrade the local database from `backend/` with `python -m alembic upgrade head` (head `0008_reviews`, including `0005_vocabulary`). Restart the API and frontend. No AI keys are needed.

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

## Course Learning

Phase 5 is approved for local use and merged via [PR #3](https://github.com/maianh183/StudyForge/pull/3). Live verification remains outstanding.

1. Run a single API process on loopback. Open **Documents** to upload or paste processed text, then open **Courses → Create a course**. Choose a title, learning objectives and up to ten processed sources. Review the provider and sharing settings before generation. No key is needed for mock mode.
2. Generate an outline, check repeated passages, rename or reorder chapters and lessons, add or remove items and expand assigned blocks to change sources. Save the draft or approve it. Approval locks structure. Title, objectives and description remain editable. To redesign an approved course, create another proposal with a distinct title.
3. Choose a chapter and lesson. Generate a draft for one lesson or the missing lessons in that chapter. Review sources, limitations and supplemental sections. Publish to replace content. Previous published versions remain readable. Reopening a lesson uses saved content. Mark completion explicitly. Publish edits before navigating or regenerating to avoid losing unsaved form changes.
4. Choose **Extract source exercises** first. The deterministic importer recognizes labeled lines like this example.

   ```text
   # Algebra
   The square of two is $2^2$.
   Q: What is two squared?
   A) Four
   B) Five
   Answer: A
   Explanation: Two times two is four.
   ```

   Review the prompt, original options and proposed key before approval. For missing keys supply JSON such as `{"correct_option_id":"A"}`, `{"correct_option_ids":["A","B"]}`, `{"correct":true}`, `{"correct":4,"tolerance":0}`, `{"accepted_answers":["four"]}` or `{"blanks":[{"accepted_answers":["four"]}]}`. Open responses use `{"manual_review":true,"reference":"Explain the reasoning"}`. Extraction handles simple labeled records and may miss multiline questions, tables and detached answer sheets. Check the original document.
5. Request supplemental questions explicitly. Review and approve or reject each draft. Regenerating replaces unapproved supplemental drafts in that chapter. Mock proposals are synthetic templates under the supplemental origin, labeled with mock provenance. Select the count, types, origin, difficulty, mode and optional time limit. Start a chapter quiz or a course final. The mixed pool fills from approved source questions first, so choose a count that also reaches the supplements.
6. Save the player URL for resumption or history. Open **Review** for pending essays and code answers. Assign bounded points, feedback and optional rubric or explicitly request a suggestion. Check criteria and uncertainty, then accept or correct it. Nothing executes learner code. Mock scoring illustrates reference word overlap only and requires reference material. The final percentage waits for every pending decision. The grade history records revisions.
7. Removing a course removes the outline, lesson revisions and draft exercises. It archives its quiz definitions. Approved questions, sessions, historical results, review records and generation records remain local. Linked source documents cannot be deleted or reprocessed while used by a course. Historical references may outlive their document.

### External provider configuration and verification

External providers start disabled. The backend reads keys from its environment or ignored `backend/.env`. Use `OPENAI_MODEL` and `GEMINI_MODEL` or the Settings model fields for a currently available structured-output model. Saved policy in SQLite takes precedence over environment defaults. Never paste keys into model fields, documents, the browser or version control.

- **Settings** controls enabled providers, default, ordered fallback list, task overrides, retries, per-request timeout and context/output caps. A manual provider takes priority. Each external provider requires explicit per-view authorization. Paid fallback additionally requires the paid fallback switch. Safety refusals stop routing. Sending data can incur charges, including retries and tests.
- Set cumulative external request and USD limits plus a conservative upper price per million tokens covering both input and output for each model. Zero limits or an absent price block external calls. The app reserves UTF-8 input bytes, schema and instruction overhead plus maximum output, then estimates cost from reported total tokens when available. Unreported usage stays unknown and retains its reservation. Caps cover this local database only. Actual pricing, reasoning tokens and service charges may differ. Use provider-side controls as well.
- Only selected normalized blocks and task fields are sent. Review them yourself for personal or confidential material. Simple local checks reject common key, email and file path patterns but cannot find every secret. No tools or executable content are supplied. Structured validation checks shape and source IDs. Check factual accuracy and any references in prose manually.
- A single local generation slot records attempts and validated outputs. The status panel shows recent jobs. Cancelling cannot undo in-flight billing. Restart marks unfinished requests interrupted. Repeat the same action to retry. Reused validated outputs avoid duplicate work. Explicit regeneration bypasses the cache. Outlines are bounded to 3,000 blocks, 200 sections and 16 requests before retries. Tables stay intact. Oversized blocks and lesson or chapter requests beyond configured limits require smaller sources or a larger supported context.
- **Live OpenAI and Gemini connectivity is NOT VERIFIED.** Only after obtaining approval for data sharing and charges, configure one provider and its price, enable it with conservative nonzero caps, set retries to zero and remove fallbacks. Use **Test connection** for that provider, confirm the billing warning and verify operational status plus usage. Select it explicitly for a small synthetic course and authorize that provider only. Check a structured outline, published lesson, question and proposed review, their source IDs, usage rows and provider billing. Repeat separately for the other provider. Disable external access afterwards. Never include credentials in evidence.

### Repeatable Phase 5 checks

Run from the repository root with the backend environment active and frontend dependencies installed. The browser script uses Windows, local Microsoft Edge, free ports 5173 and 18754, temporary storage and an isolated SQLite database. It disables external credentials and uses MockProvider. The fallback scenario uses simulated HTTP responses in pytest.

```powershell
python -m pytest -q backend/tests/test_generation.py backend/tests/test_courses.py backend/tests/test_grading.py backend/tests/test_migrations.py
node scripts/phase5.cjs
```

The browser run exercises structured upload, editing and approval, lesson math and sources, extracted and mixed quizzes, proposed and corrected grades, process restart with an interrupted job fixture, and vocabulary regression. The full test and build commands are above.
