# Development Status

## Current phase
Phase 2 — Document Processing. Phase 2 has passed owner review after Git milestone verification. Phase 3 is authorized and will proceed on `feat/phase-3-quiz-engine`.

## Completed
- Created project requirements and agent guidance.
- Established FastAPI application configuration and health endpoint.
- Added SQLAlchemy SQLite setup with a generation-job model.
- Added provider-neutral AI contracts, mock provider, OpenAI-compatible and Gemini-compatible adapters, and a fallback-capable router.
- Added safe provider settings/status endpoints that never return credentials.
- Added React/Vite shell with responsive navigation, dashboard, documents, courses, vocabulary, practice, review, statistics, and settings routes.
- Added backend unit tests for routing, fallback authorization, and structured output validation.
- Added Alembic migration configuration and an idempotent initial migration.
- Added Vitest and React Testing Library foundations with shell, navigation, API, and settings tests.
- Added frontend TypeScript type-checking as a required command.
- Corrected provider status to distinguish registered, configured, enabled, implemented, operational, and unavailable states.
- Added migration compatibility and provider API tests.
- Created the Phase 1.1 remediation report and local baseline commit.
- Connected `origin` to the official GitHub repository and renamed the primary branch to `main`.
- Added independent document validation, storage, parser selection, normalization, source references, persistence, preview, retry, duplicate handling, rename, and delete workflows.
- Added PDF, DOCX, TXT, XLSX, CSV, and PPTX parsers with structured table preservation for CSV, XLSX, and DOCX.
- Added document REST APIs and replaced the Documents placeholder with upload, drag-and-drop, paste, search, preview, rename, retry, and delete controls.
- Added ESLint and Ruff lint commands to the development workflow.
- Corrected the repository root so `D:\Code\StudyForge` is the local Git root and project files are at the GitHub repository root.
- Preserved the existing parent commit history through corrective commit `e7e1f7c7c4410c134b163b42bc98a4cdd5072540` and pushed it fast-forward to `origin/main`.
- Verified that `e7e1f7c7c4410c134b163b42bc98a4cdd5072540` contains the complete verified Phase 2 implementation. No redundant Phase 2 implementation commit was created.

## In progress
- Phase 3 preparation on `feat/phase-3-quiz-engine`.

## Pending roadmap
1. Shared Quiz Engine and deterministic assessment.
2. Vocabulary extraction, editing, four directions, mastery, and review.
3. Course generation and lesson/exercise workflows.
4. Progress dashboards, integration tests, accessibility, and stabilization.

## Known limitations and technical debt
- The OpenAI and Gemini adapters are configuration-ready but intentionally do not make network calls yet.
- Authentication, multi-user access control, OCR, advanced RAG, and secure code execution are out of scope for this phase.
- PDF table reconstruction is reported as a limitation. PPTX table and image relationships are reported as warnings. OCR and scanned documents are unsupported.
- The frontend currently uses local view state and a small API client. Feature persistence will be added with each module.

## Testing status
Backend unit tests cover AI contracts, routing, provider status, API responses, migrations, parser fixtures, storage safety, and document APIs, with 19 tests passing. Ruff, Python compilation, migration checks, and API smoke checks pass. Frontend type-checking, ESLint, Vitest with 8 tests, and the Vite production bundle pass.

## Current blockers
None for Phase 3 preparation. PDF table extraction improvement is scheduled before Phase 4 and is excluded from Phase 3.

## Repository integration
- Remote: `https://github.com/maianh183/StudyForge.git`
- Primary branch: `main`
- Remote state before push: empty
- Local baseline: `2c8a85ed3b33f9c8fa4ced726d20abea83c1f24b`
- Corrected local Git root: `D:\Code\StudyForge`
- Integration status: Root-level correction pushed successfully. Local `main` and `origin/main` are synchronized at `a6c4186f28c9db1bb2fde695d4aebaac7341b93e`.
- Parent repository: `D:\Code\.git` remains untouched and unrelated sibling files were not moved or tracked.

## Recommended next step
Phase 3 is authorized. Create `feat/phase-3-quiz-engine` and implement the shared Quiz Engine with deterministic assessment only.
