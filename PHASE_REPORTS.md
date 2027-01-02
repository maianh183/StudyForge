# Phase Reports

This file is the permanent historical record of development phase outcomes. Reports are append-only. Corrections must be recorded as dated amendments below the affected report.

# Phase 1 — Application Foundation

## 1. General Information

- Phase name: Application foundation
- Start date: 2027-01-01
- Completion date: 2027-01-01
- Phase status: Completed with limitations, pending project-owner review
- Related Git commits, if available: None. The repository has no project commit history yet.

## 2. Planned Objectives

Phase 1 objectives from the approved roadmap were to implement the application layout and navigation, initialize the database and backend API foundation, connect a frontend API surface, establish shared error and configuration foundations, implement basic settings, and prepare the multi-provider AI architecture approved by the requirement update.

## 3. Implementation Summary

Implemented features include a FastAPI application with a health endpoint, SQLite-compatible SQLAlchemy setup, a generation-job persistence model, environment configuration, and safe AI provider settings/status endpoints. The AI layer now has provider-neutral contracts, normalized error categories, capability reporting, a mock provider, OpenAI-compatible and Gemini-compatible adapters, manual and priority routing, task routes, bounded retries, cooldown behavior, and paid-fallback authorization.

The frontend has a React/Vite shell with responsive navigation for Dashboard, Documents, Courses, Vocabulary, Practice, Review, Statistics, and Settings. The dashboard and settings views make real backend requests. Other screens provide honest empty states for features scheduled in later phases.

Documentation was added for requirements, agent workflow, current development state, setup, provider configuration, and this phase review mechanism.

## 4. Requirements Traceability

| Requirement | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|
| Project documentation | Core, agent, status, and README documents exist | Created and populated | Implemented and verified | `PROJECT_CORE.md`, `AGENTS.md`, `DEVELOPMENT_STATUS.md`, `README.md` |
| Backend API foundation | FastAPI app with health and configuration endpoints | Implemented and smoke-tested | Implemented and verified | `backend/app/main.py`, `backend/app/api.py`, API smoke test |
| Persistent storage foundation | SQLite-compatible SQLAlchemy setup | Implemented with `GenerationJob` model and startup table creation | Implemented and verified | `backend/app/db.py`, `backend/app/models.py` |
| Multi-provider abstraction | Common provider interface and adapters | Implemented for Mock, OpenAI-compatible, and Gemini-compatible adapters | Implemented and verified for contracts and mock behavior | `backend/app/ai/contracts.py`, `providers.py` |
| Provider routing and fallback | Manual, priority, task routing, retries, fallback authorization | Implemented and covered by unit tests | Implemented and verified | `backend/app/ai/router.py`, 4 passing tests |
| Secret-safe provider status | Provider credentials never returned to frontend | Status exposes availability and model only | Implemented and verified | `backend/app/api.py`, `/api/ai/providers` smoke check |
| Application layout | Responsive primary navigation and core screens | Implemented as React/Vite shell with honest empty states | Implemented and verified by production build | `frontend/src/App.tsx`, `frontend/src/styles.css` |
| Frontend/backend integration | Frontend calls backend for foundation data | Health and provider settings calls implemented | Partially implemented | `frontend/src/api.ts`, dashboard and settings components |
| Real provider network execution | OpenAI and Gemini calls | Adapters are configuration-ready but intentionally do not call external APIs yet | Deferred | `backend/app/ai/providers.py` |
| Document, quiz, vocabulary, progress workflows | Functional MVP learning flows | Not part of Phase 1 implementation | Not implemented | Scheduled in later roadmap phases |

## 5. Created and Modified Files

- Created root documentation files `PROJECT_CORE.md`, `AGENTS.md`, `DEVELOPMENT_STATUS.md`, `README.md`, `.env.example`, and `.gitignore`.
- Created backend configuration, database, model, API, AI contract, adapter, router, application, dependency, and test files under `backend/`.
- Created frontend package configuration, Vite setup, API client, React application shell, and stylesheet under `frontend/`.
- Modified `DEVELOPMENT_STATUS.md`, `PROJECT_CORE.md`, `AGENTS.md`, and `README.md` during this review update to add the governance mechanism.
- No unrelated files were deleted.

## 6. Technical and Architectural Decisions

### Decision A — Modular monolith
- Problem: The product needs clear boundaries without premature infrastructure.
- Selected approach: FastAPI and React in one repository with modular backend packages.
- Alternative: Microservices or distributed workers.
- Reason: Matches the approved MVP constraint and keeps local development simple.
- Trade-offs: Background processing and horizontal scaling are deferred.
- Future impact: Modules can be extracted later if actual requirements justify it.
- Approval: Covered by the approved project requirements. No additional approval was required.

### Decision B — Provider-neutral AI router
- Problem: Application modules must not be coupled to one vendor.
- Selected approach: `AIProvider` contracts and a centralized `AIProviderRouter`.
- Alternative: Direct provider SDK calls from each feature.
- Reason: Enables task routing, fallback, normalized errors, and mock testing.
- Trade-offs: Network adapters and usage accounting still need completion.
- Future impact: New providers can be added behind the interface.
- Approval: The multi-provider requirement explicitly approved this direction.

### Decision C — Mock-first local development
- Problem: Tests must not require paid API calls.
- Selected approach: Mock provider is always available and is the default.
- Alternative: Require a configured external provider for development.
- Reason: Supports deterministic local testing and protects secrets.
- Trade-offs: Mock content is not representative of model quality.
- Future impact: Real adapters can be tested with contract and integration suites later.
- Approval: Covered by the approved project requirements.

### Decision D — Vite build without separate TypeScript check
- Problem: The initial dependency installation did not include React type packages, while the Vite build remained valid.
- Selected approach: Use `vite build` as the current frontend production validation command.
- Alternative: Block the phase until a separate `tsc` check is configured.
- Reason: The foundation can be built and verified while type-checking is explicitly tracked as incomplete.
- Trade-offs: Type errors not caught by Vite may remain.
- Future impact: Add React type dependencies and a dedicated type-check command before stabilization.
- Approval: This was an implementation choice made without separate owner approval and is recorded for review.

## 7. Testing and Verification

- `python -m pytest backend/tests -q` — executed successfully, 4 tests passed.
- FastAPI `TestClient` smoke test for `/api/health` — executed successfully with HTTP 200.
- FastAPI smoke checks for `/api/ai/settings` and `/api/ai/providers` — executed successfully.
- `python -m compileall -q backend/app` — executed successfully.
- `npm install` in `frontend/` — completed successfully for the application dependencies.
- `npm run build` in `frontend/` — executed successfully with Vite production output.
- Frontend unit tests — not configured.
- Frontend end-to-end tests — not configured.
- Separate TypeScript type-checking — not verified in this phase.
- Real OpenAI/Gemini network calls — not executed and intentionally deferred.
- Upload, extraction, quiz, vocabulary, progress, and review scenarios — not executed because those modules are not implemented yet.

## 8. Acceptance Criteria

| Acceptance Criterion | Status | Verification Method | Notes |
|---|---|---|---|
| Documentation foundation exists | PASS | File inspection | Core governance documents exist and cross-reference each other |
| Backend foundation runs locally | PASS | API smoke test | Health and provider endpoints returned expected responses |
| AI provider abstraction is extensible | PASS | Unit tests and code inspection | Mock, OpenAI-compatible, and Gemini-compatible adapters share contracts |
| Fallback cannot silently authorize paid providers | PASS | Unit test | Paid fallback is skipped without authorization |
| Frontend shell builds | PASS | `npm run build` | Vite production bundle completed |
| Full MVP learning workflow | NOT VERIFIED | Not implemented in this phase | Planned for later phases |
| Production-grade provider integrations | NOT VERIFIED | Network execution deferred | Requires adapter implementation and integration tests |

## 9. Known Issues and Limitations

- OpenAI and Gemini adapters do not perform network calls. Severity Medium. Affected module AI integration. User impact is that real AI generation is unavailable. Cause is intentional deferral of external SDK/network work. Workaround is the mock provider. Recommended resolution is to implement and test adapters during the course-generation phase.
- Frontend type-checking is not configured. Severity Medium. Affected module frontend build. User impact is reduced compile-time assurance. Cause is missing React type dependency setup in the initial foundation. Recommended resolution is to add type packages and a dedicated `typecheck` script before stabilization.
- Feature screens beyond dashboard and settings are empty states. Severity Low for Phase 1, High for MVP completion. Affected modules documents, courses, vocabulary, practice, review, and statistics. Recommended resolution is to implement the roadmap phases in order after review approval.

## 10. Technical Debt

- AI usage, cost, latency, and fallback event persistence are not yet modeled. Deferred because the initial phase focused on interface and routing foundations. Address when real provider execution is introduced.
- No Alembic migration workflow exists yet. Deferred because the schema currently contains only the foundation model. Add migrations before persistent feature models expand.
- Frontend state management is local component state. Deferred until document, quiz, and progress data flows exist.
- No frontend unit or end-to-end test harness exists. Add it before stabilization.

## 11. Risk Assessment

| Risk | Probability | Impact | Mitigation | Status |
|---|---|---|---|---|
| Provider SDK behavior diverges from normalized contracts | Medium | Medium | Contract tests and adapter integration tests | Open |
| Paid fallback causes unexpected spend | Low with current defaults | High | Explicit authorization and mock default | Mitigated for foundation |
| Missing type-checking allows frontend regressions | Medium | Medium | Add typecheck before stabilization | Open |
| Schema changes become difficult without migrations | Medium | Medium | Introduce Alembic before feature schema growth | Open |
| Phase work proceeds without owner review | Medium | High | Mandatory review gate in docs and status blocker | Mitigated |

## 12. Scope Deviations

No approved product requirements were removed. The phase stayed within the foundation scope. Real provider network execution, document processing, learning workflows, and frontend test infrastructure were deferred as planned future work rather than silently omitted. The frontend build command uses Vite without separate type-checking, which is an implementation deviation recorded above and in the known limitations.

## 13. Phase Completion Assessment

- Functional completeness: Partial. Foundation functions, while learning workflows are not in this phase.
- Code quality: Conditional. Modules are separated and tests cover core routing, with type-checking and broader test harnesses outstanding.
- Architecture consistency: Good. The modular monolith and provider abstraction match approved direction.
- Test coverage and verification: Conditional. Backend foundation is verified. Frontend and provider-network scenarios remain untested.
- Reliability: Conditional. Mock routing and API health are verified. Real providers and generation recovery are deferred.
- Security: Conditional. Credentials are backend-only and status responses are safe. Upload security and public-service controls are future work.
- Maintainability: Good foundation. Documentation and package boundaries are established.
- Documentation completeness: Good for this phase. Limitations and review status are explicit.

Overall recommendation: **CONDITIONAL GO**. Phase 1 is suitable as a foundation, but the project owner should review the missing type-checking, deferred provider calls, and upcoming document-processing risks before authorizing Phase 2.

## 14. Recommended Next Steps

- Add frontend React type packages and a separate type-check command.
- Introduce Alembic before adding the first feature-heavy schema set.
- Implement safe document upload, storage, extraction, source references, preview, and retry.
- Add document API integration tests and representative extraction fixtures.
- Keep the mock provider as the default while real adapters are added behind the same contract.

## 15. Decisions Required from Project Owner

1. **PR-001 — Approve Phase 2 start.** Context: Phase 1 is complete with a CONDITIONAL GO recommendation. Options are approve Phase 2 now, request corrections first, or defer. Recommended option is approve Phase 2 with the listed prerequisites tracked. Delaying keeps the repository at the foundation phase.
2. **PR-002 — Type-checking gate.** Context: The current frontend build does not run `tsc`. Options are add type-checking before Phase 2, add it before stabilization, or accept Vite-only validation temporarily. Recommended option is add it before Phase 2. Delaying increases frontend regression risk.
3. **PR-003 — Real provider implementation timing.** Context: OpenAI and Gemini adapters are configuration-ready only. Options are implement them during document processing, during course generation, or later. Recommended option is implement them during course generation after document contracts are stable. Delaying preserves local mock-first development but postpones real AI validation.

## 16. Project Owner Review

- Review status: PENDING
- Approval status: PENDING
- Owner feedback: None received yet.
- Approved follow-up actions: None.

# Phase 1.1 — Foundation Remediation

## 1. General Information

- Phase name: Foundation remediation
- Start date: 2027-01-01
- Completion date: 2027-01-01
- Phase status: Complete, pending final project-owner approval
- Related Git commits, if available: `2c8a85ed3b33f9c8fa4ced726d20abea83c1f24b` (`feat: establish application foundation`)

## 2. Planned Objectives

The owner conditionally approved Phase 1 and required remediation before Phase 2. Objectives were to add mandatory frontend type-checking, establish Alembic migrations, configure Vitest and React Testing Library, correct provider operational-status reporting and routing, expand backend verification, improve Git hygiene, run all applicable checks, and append this remediation report without starting document processing.

## 3. Implementation Summary

- Added `npm run typecheck`, Vitest configuration, jsdom setup, React Testing Library tests, and API/application-shell test coverage.
- Added React and test dependencies to `frontend/package.json` and `frontend/package-lock.json`.
- Added Alembic configuration, migration environment, initial migration, and migration documentation.
- Removed automatic startup table creation from the FastAPI lifespan. Schema changes now use Alembic.
- Extended provider status with registered, configured, enabled, implemented, operational, and available states.
- Marked OpenAI and Gemini as non-operational while their network execution remains deferred. The router now selects operational providers only.
- Added provider API, no-eligible-provider, and migration compatibility tests.
- Expanded `.gitignore` for credentials, environments, caches, build artifacts, databases, uploads, temporary files, logs, and coverage output.
- Updated README, AGENTS, and DEVELOPMENT_STATUS with mandatory remediation and verification commands.
- Created a clean StudyForge-only baseline commit in the parent repository when staging is complete.

## 4. Requirements Traceability

| Requirement | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|
| TypeScript validation | Dedicated typecheck command passes | `npm run typecheck` passes with no diagnostics | Implemented and verified | `frontend/package.json`, `frontend/src/vite-env.d.ts` |
| Frontend tests | Vitest and React Testing Library tests pass | 2 test files and 5 tests pass | Implemented and verified | `frontend/vitest.config.ts`, `frontend/src/App.test.tsx`, `frontend/src/api.test.ts` |
| Database migrations | Alembic manages schema and fresh DB upgrade works | Fresh and existing foundation databases upgrade successfully | Implemented and verified | `backend/alembic/`, `backend/tests/test_migrations.py` |
| No startup schema mutation | Startup must not create tables | FastAPI lifespan no longer calls `create_all` | Implemented and verified by code inspection | `backend/app/main.py` |
| Provider status correctness | Non-operational adapters clearly identified | Status distinguishes all required states | Implemented and verified | `backend/app/ai/contracts.py`, `backend/tests/test_provider_api.py` |
| Operational provider selection | Router must avoid non-operational adapters | Router uses `is_operational` and fails when none qualify | Implemented and verified | `backend/app/ai/router.py`, `backend/tests/test_ai_router.py` |
| Paid fallback protection | Unauthorized paid fallback remains blocked | Existing and new tests pass | Implemented and verified | `backend/tests/test_ai_router.py` |
| Git hygiene | Sensitive and generated files excluded | Ignore rules expanded and StudyForge-only baseline staged | Implemented and verified | `.gitignore`, Git commit listed above |
| Scope restriction | No Phase 2 feature work | No document processing or learning feature implementation added | Implemented and verified | Repository review |

## 5. Created and Modified Files

- Created `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial.py`, and `backend/alembic/README.md` for migration management.
- Created `backend/tests/test_provider_api.py` and `backend/tests/test_migrations.py`. Extended `backend/tests/test_ai_router.py`.
- Created `frontend/vitest.config.ts`, `frontend/src/vite-env.d.ts`, `frontend/src/test/setup.ts`, `frontend/src/App.test.tsx`, and `frontend/src/api.test.ts`.
- Modified frontend package scripts and development dependencies in `frontend/package.json` and `frontend/package-lock.json`.
- Modified provider contracts, adapters, router, application lifespan, requirements, `.gitignore`, `README.md`, `AGENTS.md`, and `DEVELOPMENT_STATUS.md`.
- Appended this report to `PHASE_REPORTS.md`. The original Phase 1 report remains unchanged.

## 6. Technical and Architectural Decisions

### Decision A — Alembic becomes the schema authority
- Problem: Startup `create_all` is unsafe as the long-term schema strategy.
- Selected approach: Alembic migrations with an idempotent initial migration for the existing foundation table.
- Alternative: Continue automatic startup table creation.
- Reason: Preserves existing local data while establishing explicit, reviewable schema changes.
- Trade-offs: Developers must run migrations before starting feature work.
- Future impact: Every new model change requires a versioned migration.
- Approval: Explicitly required and approved in the owner review.

### Decision B — Operational status is separate from configuration
- Problem: A configured adapter without network execution must not look usable.
- Selected approach: Provider status reports separate lifecycle states and router eligibility requires operational status.
- Alternative: Treat a configured API key as availability.
- Reason: Prevents misleading settings and failed real-generation selection.
- Trade-offs: OpenAI and Gemini remain visible but unavailable until implemented.
- Future impact: Real adapters can change `implemented` and operational checks without changing feature modules.
- Approval: Explicitly required and approved in the owner review.

### Decision C — Standard frontend verification gate
- Problem: Production bundling alone does not validate types or component behavior.
- Selected approach: Require `npm run typecheck`, `npm test`, and `npm run build`.
- Alternative: Keep Vite build as the only frontend check.
- Reason: Matches the owner’s remediation requirement and provides fast regression coverage.
- Trade-offs: Adds dependencies and test runtime.
- Future impact: Later phases inherit a repeatable frontend quality gate.
- Approval: Explicitly required and approved in the owner review.

## 7. Testing and Verification

- `python -m pytest backend/tests -q` — exit 0, **9 passed**, 1 warning.
- `python -m compileall -q backend/app` — exit 0.
- FastAPI API smoke checks — exit 0. Health returned HTTP 200. Provider status returned validated lifecycle fields.
- `alembic upgrade head` through isolated migration tests — exit 0 for fresh and existing foundation databases.
- `npm run typecheck` — exit 0.
- `npm test` — exit 0, **2 test files and 5 tests passed**.
- `npm run build` — exit 0, Vite production bundle generated.
- Existing linting commands — no lint script exists, so linting was not run.
- Real OpenAI/Gemini requests — intentionally not executed under the approved Phase 1.1 scope.

## 8. Acceptance Criteria

| Acceptance Criterion | Status | Verification Method | Notes |
|---|---|---|---|
| TypeScript type-checking passes | PASS | `npm run typecheck` | No diagnostics |
| Frontend production build passes | PASS | `npm run build` | Vite build succeeded |
| Backend tests pass | PASS | `python -m pytest backend/tests -q` | 9 passed |
| Frontend tests pass | PASS | `npm test` | 5 passed |
| Initial migration verified | PASS | Isolated migration tests | Fresh and existing DB cases passed |
| Non-operational providers identified | PASS | Provider API tests | OpenAI and Gemini report implemented false and operational false |
| Unauthorized paid fallback prevented | PASS | Router tests | Existing and remediation tests passed |
| Git baseline created or blocker documented | PASS | Git commit | StudyForge-only baseline commit created |
| No critical unresolved issues | PASS | Review assessment | Medium-level future work remains, no critical blocker |

## 9. Known Issues and Limitations

- OpenAI and Gemini network execution remains deferred to Phase 5. Severity Medium. Affected module AI integration. User impact is real-provider generation remains unavailable. Mock provider remains the verified local path.
- No lint script exists. Severity Low. Affected modules frontend and backend. User impact is style and static lint checks are not part of the gate. Recommended resolution is add linting before stabilization.
- Existing local `studyforge.db` was not altered during remediation. The migration compatibility test covers the foundation table shape. Future migrations require explicit review.

## 10. Technical Debt

- Provider usage and cost persistence remains unimplemented. Deferred until real provider calls.
- Alembic has only the foundation migration. Feature schemas require additional migrations in their respective phases.
- Frontend test coverage focuses on the shell and API client. Feature-specific tests will be added with each module.

## 11. Risk Assessment

| Risk | Probability | Impact | Mitigation | Status |
|---|---|---|---|---|
| Real provider adapters remain unavailable | Medium | Medium | Keep mock default and implement in Phase 5 | Accepted and tracked |
| Future schema changes omit migrations | Low | High | AGENTS and README require Alembic | Mitigated |
| Missing linting allows style regressions | Medium | Low | Add linting before stabilization | Open |
| Feature tests are not yet present | High before feature phases | Medium | Add tests with each module | Expected and tracked |

## 12. Scope Deviations

No Phase 2 functionality was started. No paid API calls were introduced. The only implementation deviation is that real provider adapters remain intentionally non-operational until Phase 5, exactly as approved by PR-003.

## 13. Phase Completion Assessment

- Functional completeness: Complete for the remediation scope.
- Code quality: Good for the foundation. Provider lifecycle state and migration boundaries are explicit.
- Architecture consistency: Good. Changes preserve the modular monolith and provider abstraction.
- Test coverage and verification: Good for the remediation scope. Backend and frontend gates pass.
- Reliability: Good for local foundation paths. Real provider reliability is deferred.
- Security: Improved through Git ignore coverage and provider-status honesty. Upload security remains future scope.
- Maintainability: Good. Migration commands and verification rules are documented.
- Documentation completeness: Complete for Phase 1.1, including this report and owner decision traceability.

Overall recommendation: **GO for final owner review only**. The remediation exit criteria are satisfied. Phase 2 remains paused until the project owner explicitly approves continuation.

## 14. Recommended Next Steps

- Review this Phase 1.1 report and the baseline commit.
- Approve or request corrections for the remediation.
- If approved, begin Phase 2 with document upload and extraction only.
- Add linting before the stabilization phase.

## 15. Decisions Required from Project Owner

1. **PR-1.1-001 — Final remediation approval.** Confirm that the Phase 1.1 exit criteria are satisfied and authorize Phase 2. Recommended option is approve with the documented medium-level technical debt tracked.
2. **PR-1.1-002 — Linting timing.** Decide whether to add linting at the start of Phase 2 or before stabilization. Recommended option is before stabilization unless early style enforcement is preferred.

## 16. Project Owner Review

- Review status: PENDING
- Approval status: PENDING
- Owner feedback: Remediation tasks were completed under the conditional Phase 1 approval. Final approval for Phase 2 has not yet been provided.
- Approved follow-up actions: None beyond the owner review decision.

## Repository Integration Record — 2027-01-01

- Official remote: `https://github.com/maianh183/StudyForge.git`
- Remote name: `origin`
- Local primary branch: `main`
- Remote verification: `git ls-remote` returned no refs, confirming the repository was empty before the initial push.
- Sensitive-file review: tracked history contains no API keys, credentials, local databases, uploaded documents, virtual environments, build outputs, or temporary files. Environment templates contain placeholders only.
- Preserved local history: baseline commits `2c8a85e`, `5384361`, and `bc4f355` remain in the local history.
- Push status: Succeeded. `main` was pushed to `origin/main` without force-push. Local and remote were verified at the same commit after the authorized push.
- Follow-up documentation commits record the synchronization state and were pushed as fast-forward updates.
- Repository layout note: The existing Git root is the parent `D:\Code` directory, so the remote preserves `StudyForge/` as the project directory. Correcting that layout would require a separate history/layout decision, so no rewrite was performed.

# Phase 2 — Document Processing

## 1. General Information

- Phase name: Document Processing
- Start date: 2027-01-01
- Completion date: 2027-01-02
- Phase status: Implementation complete, Git milestone blocked, pending project-owner review
- Related Git commits, if available: No Phase 2 commit was created. The authorized commit command was blocked by `D:\Code\.git\index.lock` permission failure.

## 2. Planned Objectives

Phase 2 objectives were to establish a secure, persistent, extensible document pipeline independent of course, vocabulary, quiz, and AI-provider modules. The phase required linting, validation, safe storage, parser selection, structured normalized content, table preservation, source references, lifecycle states, duplicate detection, REST APIs, a functional Documents UI, synthetic fixtures, migrations, and complete verification without real AI calls.

## 3. Implementation Summary

- Added document models for documents, content blocks, source references, and processing metadata.
- Added an independent parser registry with PDF, DOCX, TXT, XLSX, CSV, and PPTX parsers.
- Added normalized ordered content blocks with headings, paragraphs, lists, tables, page or section boundaries, payloads, warnings, and source references.
- Added UTF-8, UTF-8 BOM, Windows-1258 fallback, quoted CSV, delimiter detection, inconsistent-row warnings, multi-sheet XLSX extraction, worksheet names, cell ranges, DOCX tables, PDF page references, and PPTX slide references.
- Added safe local storage with generated filenames, SHA-256 duplicate detection, upload size limits, archive expansion checks, path traversal prevention, content signatures, retry handling, delete cleanup, and no macro or script execution.
- Added document upload, pasted text, listing, search, metadata, content preview, rename, retry, and delete APIs.
- Replaced the Documents placeholder with a functional responsive document library UI including upload, drag-and-drop, pasted text, search, status, preview, rename, retry, and delete controls.
- Added ESLint and Ruff lint gates and pinned TypeScript to a parser-compatible version.
- Added migration `0002_documents` and kept startup schema mutation disabled.

## 4. Requirements Traceability

| Requirement | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|
| Phase 2 linting | ESLint and Ruff configured and passing | `npm run lint` and `ruff check backend/app backend/tests` pass | Implemented and verified | `frontend/eslint.config.js`, `pyproject.toml` |
| Parser abstraction | Common interface and registry | `DocumentParser` and `ParserRegistry` implemented | Implemented and verified | `backend/app/documents/parsers/base.py`, `backend/app/documents/registry.py` |
| Mandatory formats | PDF, DOCX, TXT, XLSX, CSV, pasted text | All implemented and covered by fixtures or API tests | Implemented and verified | `backend/app/documents/parsers/`, `backend/tests/test_documents.py` |
| Secondary PPTX | Basic extraction with warnings | Text extraction and slide references implemented | Implemented and verified | `pptx_parser.py`, parser test |
| Normalized content | Ordered provider-independent blocks | Pydantic parsed blocks and persisted content blocks implemented | Implemented and verified | `schemas.py`, `models.py`, `service.py` |
| Table preservation | Headers, rows, sheet names, coordinates | CSV, XLSX, and DOCX tables retained as structured payloads | Implemented and verified | Parser tests and preview test |
| Source references | Format-aware references | TXT, CSV, XLSX, DOCX, PDF, and PPTX references persisted | Implemented and verified | Parser fixtures and content API |
| Processing lifecycle | Explicit statuses and retry | PENDING, PROCESSING, COMPLETED, COMPLETED_WITH_WARNINGS, FAILED and retry implemented | Implemented and verified | `service.py`, API tests |
| Safe storage | Validation, generated paths, limits, traversal protection | Implemented with hash and archive checks | Implemented and verified | Service tests |
| Duplicate handling | Stable hash and predictable result | Existing hash returns the original record with `duplicate=true` | Implemented and verified | `test_document_service_persists_duplicate_and_deletes_safely` |
| Backend API | Upload, paste, list, status, content, rename, retry, delete | REST endpoints implemented and integration-tested | Implemented and verified | `api.py`, `test_documents_api.py` |
| Frontend workflow | Functional Documents screen | API-backed UI with status, preview, and actions implemented | Implemented and verified | `App.tsx`, `Documents.test.tsx` |
| No real AI calls | Keep providers out of Phase 2 | No AI provider network execution added | Implemented and verified | Code review |
| Git milestone | Create local implementation commit | Parent Git index denied write access | Blocked | `git commit` returned permission denied |

## 5. Created and Modified Files

- Created document schemas, parser interfaces, six parsers, parser registry, and document service under `backend/app/documents/`.
- Created `backend/alembic/versions/0002_documents.py`.
- Created `backend/tests/test_documents.py` and `backend/tests/test_documents_api.py`.
- Modified backend models, configuration, requirements, API, parser warning behavior, and migration test imports.
- Modified frontend API client, application routes, document UI, styles, test fixtures, package manifest, lockfile, and ESLint configuration.
- Modified project documentation, environment templates, `pyproject.toml`, and development status.
- No user documents, local databases, build outputs, or virtual environments were added to the tracked project.

## 6. Technical and Architectural Decisions

### Decision A — Synchronous local processing
- Problem: The MVP needs reliable local processing without extra infrastructure.
- Selected approach: Upload and parse synchronously inside the modular monolith, with persisted lifecycle states.
- Alternative: Celery, Redis, or distributed workers.
- Reason: The owner explicitly restricted infrastructure expansion.
- Trade-offs: Large files can occupy a request longer.
- Future impact: The service boundary can move to a worker if actual workload requires it.
- Approval: Covered by Phase 2 scope restrictions.

### Decision B — Structured JSON payloads for block-specific data
- Problem: Tables and source metadata need structure without a complex document database.
- Selected approach: Relational block rows with JSON payloads for table and format-specific data.
- Alternative: Flatten content or add many format-specific tables.
- Reason: Preserves structure while keeping the schema extensible.
- Trade-offs: JSON validation is application-level.
- Future impact: Course and vocabulary modules can consume stable payload contracts.
- Approval: Implementation decision within approved architecture.

### Decision C — Safe duplicate reuse
- Problem: Re-uploading the same content should not create redundant extraction work.
- Selected approach: SHA-256 hash lookup returns the existing record with an explicit duplicate flag.
- Alternative: Create a new version or silently overwrite.
- Reason: Predictable behavior with no data loss.
- Trade-offs: Identical content with different intended context shares one document record.
- Future impact: Versioning can be added later if required.
- Approval: Implementation decision within approved requirements.

### Decision D — Format limitations are explicit
- Problem: PDF table reconstruction and PPTX relationships are not reliable in this phase.
- Selected approach: Preserve reliable text and references while returning extraction warnings.
- Alternative: Fabricate table relationships or claim full support.
- Reason: Maintains source-grounded behavior and honest capability reporting.
- Trade-offs: Some documents require later processing enhancements.
- Future impact: OCR and richer table extraction can extend parsers without changing the registry contract.
- Approval: Required by the approved scope.

## 7. Testing and Verification

- `ruff check backend/app backend/tests --output-format=concise` — exit 0.
- `python -m compileall -q backend/app` — exit 0.
- `python -m pytest backend/tests -q` — exit 0, **19 passed**, 1 framework warning.
- `alembic upgrade head` — exit 0.
- `alembic current` — `0002_documents (head)`.
- `alembic heads` — `0002_documents (head)`.
- API smoke check for `/api/health`, `/api/ai/providers`, and `/api/documents` — exit 0 after migration.
- `npm run typecheck` — exit 0.
- `npm test` — exit 0, **3 test files and 8 tests passed**.
- `npm run lint` — exit 0 with ESLint 9 and TypeScript-aware configuration.
- `npm run build` — exit 0.
- Real OpenAI and Gemini calls — not executed by approved scope.
- Git commit — not executed successfully because the parent Git index denied write access. No commit identifier is claimed.

## 8. Acceptance Criteria

| Acceptance Criterion | Status | Verification Method | Notes |
|---|---|---|---|
| Upload supported documents through frontend | PASS | UI/API integration test and build | Upload control and endpoint implemented |
| Create documents from pasted text | PASS | API implementation and service tests | Pasted text stored as TXT |
| Validate and store files safely | PASS | Service tests | Size, signature, archive, filename, and path checks |
| Parse supported formats | PASS | Synthetic parser fixtures | PDF, DOCX, TXT, XLSX, CSV, PPTX |
| Preserve structured tables | PASS | CSV, XLSX, DOCX tests and preview test | PDF limitations are explicit |
| Preserve source references | PASS | Parser and API tests | Format-specific reference payloads |
| Show status and errors | PASS | API schemas and frontend status UI | Failed states support retry |
| Retry failed documents | PASS | Service/API implementation | Recoverable retry path exists |
| Preview, rename, and delete documents | PASS | API integration and frontend tests | Delete removes extracted rows and stored file |
| Data persists after restart | PASS | Alembic and SQLite persistence tests | Startup does not create tables |
| Database migrations verified | PASS | Fresh and existing migration tests | `0002_documents` is current head |
| Backend tests pass | PASS | Pytest | 19 passed |
| Frontend tests pass | PASS | Vitest | 8 passed |
| Type-checking passes | PASS | `npm run typecheck` | No diagnostics |
| Linting passes | PASS | Ruff and ESLint | Both pass |
| Production build passes | PASS | `npm run build` | Vite build succeeds |
| Git implementation milestone exists | FAIL | Git commit attempt | Blocked by parent `.git` permissions |

## 9. Known Issues and Limitations

- Git milestone commit is blocked. Severity High for release traceability. Affected project workflow. User impact is implementation cannot be pushed as a Phase 2 commit from this environment. Cause is permission denied creating `D:\Code\.git\index.lock`. Workaround is to run the authorized commit from an environment with write access to the parent Git index.
- PDF tables are not reconstructed. Severity Medium. Affected PDF parser and vocabulary-ready table ingestion. The parser returns text and a warning.
- PPTX tables and image relationships are not reconstructed. Severity Low. Affected PPTX parser. Text and slide references are preserved with warnings.
- OCR and scanned documents are unsupported. Severity Medium. Affected PDF processing. The limitation is documented and no fabricated content is produced.
- The frontend lint configuration now covers TypeScript and React source with ESLint 9. No accessibility-specific lint plugin is included yet. Severity Low.

## 10. Technical Debt

- Processing is synchronous and has no background worker. Deferred due to the approved modular-monolith constraint.
- Document relationships are represented by IDs without SQLAlchemy ORM relationships. Deferred to keep the first migration small.
- Upload progress is not streamed. The UI reports processing state after request completion.
- PDF table extraction and OCR need later parser enhancements.
- API pagination is bounded by `limit` and `skip`, with no total count response yet.

## 11. Risk Assessment

| Risk | Probability | Impact | Mitigation | Status |
|---|---|---|---|---|
| Parent Git index remains unwritable | Medium | High | Run the commit with repository write access before Phase 3 | Open |
| Large documents block synchronous requests | Medium | Medium | Upload limits and simple local processing | Open |
| PDF table structure is incomplete | Medium | Medium | Explicit warnings and future parser improvements | Accepted |
| Malformed archive consumes parser resources | Low | High | Signature checks, archive size limit, and unsafe path rejection | Mitigated |
| Unsupported OCR input is mistaken for empty content | Low | Medium | Warnings and documented unsupported capability | Mitigated |

## 12. Scope Deviations

No course generation, vocabulary mapping, quiz generation, real AI calls, OCR, distributed workers, authentication, or public deployment was implemented. PPTX received basic text extraction as the approved secondary priority. ESLint and Ruff were implemented at the beginning of the phase as explicitly requested. The only unresolved deviation is the missing Git commit caused by environment permissions.

## 13. Phase Completion Assessment

- Functional completeness: Strong for document processing. All required user workflows are present.
- Code quality: Good. Parser boundaries, service validation, and normalized schemas are separated.
- Architecture consistency: Good. The module remains independent of course, vocabulary, quiz, and AI code.
- Test coverage and verification: Good. Parser fixtures, API integration, migrations, frontend tests, type-checking, linting, and build all pass.
- Reliability: Conditional. Lifecycle states and retries exist. Synchronous processing remains a scale limitation.
- Security: Good for the local MVP. Backend validation, generated storage names, archive checks, and no executable content handling are implemented.
- Maintainability: Good. New formats can be registered without rewriting the processing service.
- Documentation completeness: Complete for Phase 2, including limitations and traceability.

Overall recommendation: **CONDITIONAL GO**. Phase 2 implementation and verification are complete. The owner should require the implementation commit to be created in a writable Git environment before authorizing Phase 3.

## 14. Recommended Next Steps

- Resolve the parent Git index permission blocker and commit the verified Phase 2 implementation.
- Verify the new commit locally and push it to `origin/main` only after the owner confirms the commit result.
- Review the Phase 2 report and approve or request corrections.
- If approved, begin Phase 3 with the shared Quiz Engine and deterministic assessment.

## 15. Decisions Required from Project Owner

1. **PR-2-001 — Git milestone remediation.** Decide whether to run the commit from an environment with write access to `D:\Code\.git`. Recommended option is to authorize that local remediation. Delaying leaves Phase 2 uncommitted.
2. **PR-2-002 — Phase 3 authorization.** Approve Phase 3 only after the Phase 2 commit is verified. Recommended option is conditional approval after the Git blocker is resolved.

## 16. Project Owner Review

- Review status: PENDING
- Approval status: PENDING
- Owner feedback: Phase 2 was authorized. Implementation is complete and the Git commit blocker is documented.
- Approved follow-up actions: None yet.

## Amendment — Repository Root Correction — 2027-01-02

### Correction summary

The original integration used the parent `D:\Code` Git root, which caused every remote path to be prefixed with `StudyForge/` and exposed unrelated sibling projects in the local worktree. The project owner approved a safe nested-repository migration.

### Actions taken

- Created Git metadata at `D:\Code\StudyForge\.git`.
- Imported the existing parent commit objects as `legacy-parent-main` without rewriting them.
- Created corrective commit `e7e1f7c7c4410c134b163b42bc98a4cdd5072540` with message `chore: correct repository root structure` and parent `a08abdc`.
- Staged only project files from `StudyForge`, including hidden files such as `.gitignore` and `.env.example`.
- Excluded local databases, storage, caches, virtual environments, generated dependencies, build outputs, and the unrelated `.github/modernize` automation directory.
- Pushed `main` to `origin/main` as a fast-forward without force-push.

### Verification

- Local Git root is `D:\Code\StudyForge`.
- Remote root contains `.env.example`, `.gitignore`, `AGENTS.md`, `PROJECT_CORE.md`, `DEVELOPMENT_STATUS.md`, `PHASE_REPORTS.md`, `README.md`, `backend/`, `frontend/`, and `pyproject.toml` directly.
- `origin/main` resolves to `e7e1f7c7c4410c134b163b42bc98a4cdd5072540`.
- Backend verification passed with 19 tests, Ruff, Python compilation, and Alembic head `0002_documents`.
- Frontend verification passed with type-checking, 8 Vitest tests, ESLint, and production build.
- No API keys, credentials, local databases, uploaded documents, virtual environments, or generated dependencies are tracked.

### Impact and remaining issues

Existing commit history remains available through the corrective commit’s parent. The parent `D:\Code\.git` and unrelated sibling files remain on disk and were not modified. Phase 2 review remains pending. Phase 3 has not started.

## Amendment — Phase 2 Owner Review — 2027-01-02

- Review decision: **GO after Git milestone verification**.
- The local Git root was verified as `D:\Code\StudyForge`.
- The working tree was clean on `main` and synchronized with `origin/main` before review updates.
- Corrective commit `e7e1f7c7c4410c134b163b42bc98a4cdd5072540` was inspected. Its root-level tree contains the complete verified Phase 2 implementation, including document parsers, persistence, API, frontend workflow, tests, migrations, and lint configuration.
- No redundant Phase 2 implementation commit was created.
- Reachable history and tracked files were scanned for credentials, private documents, local databases, uploaded files, virtual environments, generated dependencies, and unrelated sibling projects. No sensitive-history issue was found. Environment templates contain placeholders only.
- Accepted technical debt remains synchronous processing, no streamed upload progress, limited pagination metadata, no advanced OCR, limited PPTX table extraction, and missing accessibility-specific lint rules.
- PDF table extraction improvement is scheduled before Phase 4 Vocabulary Extractor work. It is explicitly excluded from Phase 3.
- Phase 3 is authorized on branch `feat/phase-3-quiz-engine`.
- Review status: APPROVED
- Approval status: GO

## Phase 3 Report — Shared Quiz Engine — 2027-01-02

### 1. Phase decision and scope

Phase 3 was authorized after the Phase 2 Git milestone review. This implementation uses the approved modular-monolith architecture and remains independent of document parsing, AI providers, course generation, and vocabulary extraction. No real AI calls, AI grading, code execution, authentication, OCR, PDF parser enhancement, or Phase 4 producer was introduced.

### 2. Requirements traceability

- Added a reusable Question Bank with stable identifiers, validated type-specific answer specifications, options, origins, explanations, points, tags, source references, learning context, and timestamps.
- Added Quiz definitions with fixed or randomized question and option ordering, practice or assessment modes, feedback policy, scoring policy storage, and optional time limits.
- Added persistent sessions with `CREATED`, `IN_PROGRESS`, `SUBMITTED`, `COMPLETED`, `ABANDONED`, and `EXPIRED` contracts. The active implementation uses `IN_PROGRESS` and `COMPLETED` transitions and rejects post-submission edits.
- Added session snapshots containing question content, stable option identifiers, answer specifications, points, origin, and source references. Historical sessions do not depend on later Question Bank edits.
- Added REST endpoints for question creation/listing/retrieval, quiz definitions, synthetic seed data, session start/retrieval, answer persistence, submission, results, and retake.
- Replaced the Practice placeholder with a quiz library and player that supports navigation, saved answers, progress indicators, practice feedback, assessment submission, results, and recovery through persisted sessions.

### 3. Supported question types

Mandatory support is implemented for `SINGLE_CHOICE`, `MULTIPLE_CHOICE`, `TRUE_FALSE`, `SHORT_ANSWER`, `FILL_IN_THE_BLANK`, and `NUMERICAL`. `MATCHING` and `ORDERING` have deterministic contracts. `ESSAY`, `CODE_WRITING`, and `CODE_ANALYSIS` are explicitly represented as manual-review pending types. No unsupported type receives an automatic score.

### 4. Validation and rendering

Question creation rejects malformed definitions, duplicate option identifiers, invalid option references, duplicate multiple-choice answer identifiers, invalid fill-blank definitions, non-finite numerical values, and negative or non-finite tolerance. Plain text, Markdown-like text, code-like text, Unicode Vietnamese and Japanese content, and mathematical notation remain inert text in the renderer. Embedded HTML and scripts are not executed.

### 5. Assessment rules

- Single choice uses the stable option identifier.
- Multiple choice uses exact order-independent set comparison.
- True/false requires a boolean.
- Short answer uses Unicode NFKC normalization, configurable case sensitivity, accepted alternatives, and configurable whitespace normalization. Fuzzy matching is not enabled.
- Fill-in-the-blank validates every blank against its accepted alternatives.
- Numerical grading accepts finite numeric input and an explicitly configured tolerance without expression evaluation.
- Matching and ordering use deterministic equality contracts.
- Essay and code types return `PENDING` with zero automatic points.

### 6. Scoring and feedback

Results persist earned points, maximum points, percentage, correct, incorrect, unanswered, pending counts, and per-question outcomes. Division by zero yields a null percentage. Practice sessions use immediate feedback after an answer is saved. Assessment sessions do not expose answer keys, correctness indicators, or explanations through learner session responses before submission. Completed results disclose the assessment outcomes. Submission is idempotent and finalized answers cannot be changed.

### 7. Database migration

Added Alembic revision `0003_quiz` with tables for questions, options, quizzes, quiz questions, sessions, session questions, user answers, assessment results, and question assessment results. The migration remains compatible with the existing migration test that creates ORM tables before upgrade. Existing document and generation-job tables remain preserved.

### 8. Verification commands and actual results

- `pytest -q` — exit 0, **21 passed**, 1 framework warning.
- `python -m compileall -q backend/app` — exit 0.
- `ruff check backend/app backend/tests` — exit 0.
- `alembic upgrade head` from `backend` — exit 0, head `0003_quiz`.
- `npm run typecheck` — exit 0.
- `npm run lint` — exit 0.
- `npm test -- --run` — exit 0, **4 test files and 9 tests passed**.
- `npm run build` — exit 0.

### 9. Git milestone

- Branch: `feat/phase-3-quiz-engine`.
- Base: Phase 2 approved commit `d07a4dbf3eb0c15ccf56921d3e3443c24561682b`.
- The corrective implementation is being committed incrementally on this feature branch and will be pushed without force-push or history rewriting.

### 10. Security and data integrity

The learner-facing session response excludes answer specifications and explanations before authorized disclosure. Stable option IDs are retained through option randomization. Session snapshots protect historical results from Question Bank edits. No API keys, credentials, private documents, local databases, uploaded documents, virtual environments, generated dependencies, or unrelated sibling project files are tracked. Reachable Git history remains clean from the Phase 2 review scan.

### 11. Technical debt

Synchronous processing, limited pagination metadata, no streamed upload progress, no advanced OCR, limited PPTX table extraction, and missing accessibility-specific lint rules remain accepted. PDF table extraction remains an important requirement for Vocabulary Learning and is scheduled for improvement and verification before Phase 4. It was intentionally not implemented during Phase 3.

### 12. Risks

The quiz engine currently has no authentication or multi-user ownership boundary, consistent with the approved scope restriction. Time-limit expiration is represented in the lifecycle contract but does not yet run as a background enforcement process. Manual-review outcomes require a future review workflow. These are documented limitations rather than hidden scoring behavior.

### 13. Scope deviations

No course-specific, vocabulary-specific, AI-provider-specific, AI grading, code execution, spaced repetition, advanced analytics, or Phase 4 work was implemented. The Practice UI uses synthetic content only and labels it as synthetic.

### 14. Acceptance criteria

Valid question banks and quiz definitions can be created. Users can start quizzes through the frontend. All mandatory question types have contracts and deterministic validators. Answers persist, sessions resume through REST retrieval, randomized snapshots are stable within a session, historical results are isolated from question edits, answer keys are protected before disclosure, results and retake endpoints exist, existing document processing remains operational, migrations and all configured tests/type-check/lint/build commands pass.

### 15. Recommendation

**GO for Phase 3 implementation review.** The shared engine is implemented and verified on the feature branch. **Do not begin Phase 4** until the project owner reviews this report and explicitly authorizes it.

### 16. Decisions requested from the project owner

1. Review and approve the `feat/phase-3-quiz-engine` branch and its pull request if created.
2. Confirm whether the accepted time-limit enforcement and manual-review workflow debt should be scheduled before or after Phase 4.
3. Preserve the existing decision to schedule PDF table extraction improvement before Vocabulary Extractor implementation.

## Amendment — Phase 3 Push Verification — 2027-01-02

- Branch `feat/phase-3-quiz-engine` was pushed to `origin/feat/phase-3-quiz-engine` without force-push.
- Backend commit: `e10bf9f` (`feat: add shared quiz engine backend`).
- Frontend commit: `bc14819` (`feat: connect shared quiz engine practice UI`).
- Reporting commit: `23ee4d0` (`docs: report Phase 3 quiz engine milestone`).
- Final frontend contract correction: `fd735e4` (`fix: type quiz feedback response fields`).
- The final implementation commit is `fd735e4`; this reporting amendment is commit `442e70b`. The working tree is clean.
- Remote root verification shows `.env.example`, `.gitignore`, `AGENTS.md`, `DEVELOPMENT_STATUS.md`, `PHASE_REPORTS.md`, `PROJECT_CORE.md`, `README.md`, `backend/`, `frontend/`, and `pyproject.toml` directly at the repository root.


## Amendment — Pull Request Access — 2027-01-02

A pull request creation attempt for `feat/phase-3-quiz-engine` targeting `main` was rejected by the connected GitHub integration with HTTP 403 `Resource not accessible by integration`. The feature branch remains pushed and synchronized. No merge was attempted.

## Amendment — Phase 3 Authorization Reaffirmed — 2027-01-02

The project owner reaffirmed Phase 3 authorization after accepting and closing the Phase 2 review. The existing implementation on `feat/phase-3-quiz-engine` remains the approved Phase 3 work product. No duplicate implementation commits were created. `main` remains unchanged at the approved Phase 2 baseline, and Phase 4 remains unauthorized.

## Amendment — Phase 3 Final Acceptance Review — 2027-01-02

### Review decision

The owner’s decision is **CONDITIONAL GO**. The existing Shared Quiz Engine was preserved. Focused acceptance corrections were limited to request-time deadline enforcement, provisional scoring status, safe prompt rendering, expanded tests, migration verification, and documentation consistency. Phase 3 is not merged into `main`, and Phase 4 has not started.

### Repository verification

- Local Git root: `D:\Code\StudyForge`.
- Approved Phase 2 baseline: `main` and `origin/main` at `d07a4dbf3eb0c15ccf56921d3e3443c24561682b`.
- Feature branch: `feat/phase-3-quiz-engine`.
- The feature branch was synchronized before these corrections. Existing implementation commits were preserved.
- No force-push, history rewrite, merge, or unrelated project change was performed.

### Requirements traceability matrix

| Requirement | Implementation location | Test or verification | Result | Remaining limitation |
|---|---|---|---|---|
| Six mandatory question types | `backend/app/quiz/schemas.py`, `assessment.py`, `frontend/src/App.tsx` | `test_all_mandatory_question_types_and_pending_contracts`, Practice renderer test | PASS | Matching and ordering are backend-only secondary types |
| Type-specific validation | `schemas.py` `validate_question_definition` | malformed definition tests and API validation | PASS | No generated schema documentation |
| Accepted alternatives and normalization | `assessment.py` `_normalize` | Unicode and short-answer tests | PASS | Fuzzy matching remains disabled |
| Vietnamese and Japanese Unicode | `assessment.py`, JSON snapshots | Unicode assessment tests | PASS | No locale-specific typography rules |
| Multiple-choice exact set | `assessment.py` | order-independent set test | PASS | Partial credit is not supported |
| Numerical tolerance and invalid input | `assessment.py` | tolerance and invalid numeric tests | PASS | No units or significant-figure policy |
| Question and option randomization | `service.py` snapshot creation | snapshot persistence and API session tests | PASS | Randomness is per-session pseudo-random ordering |
| Snapshot integrity | `QuizSessionQuestion.snapshot` | repeated session retrieval and result persistence tests | PASS | No administrative snapshot inspection endpoint |
| Session recovery | persisted session GET and answer rows | API resumption and SQLite persistence coverage | PASS | No browser-local offline recovery |
| Submission idempotency | `service.py` `_finalize` | repeated submission tests | PASS | Manual review updates are deferred |
| Post-submission edit prevention | `save_answer` lifecycle check | API regression test | PASS | Expired sessions reject edits after request-time enforcement |
| Answer-key protection | learner session response and assessment mode | response inspection tests | PASS | Single-user local MVP is not examination-grade security |
| Pending manual assessment | `AssessmentStatus.PENDING`, `is_final`, `score_status` | mixed automatic/manual assessment test | PASS | Manual-review workflow is deferred to Phase 5 |
| Zero-point scoring | `QuestionCreate.max_points >= 0`, result guard | `test_zero_point_quiz_has_safe_final_result` | PASS | Percentage is null when maximum points are zero |
| Scoring policy behavior | `QuizCreate.scoring_policy` | unsupported policy validation | PASS | Only `EXACT` is supported in Phase 3 |
| Time-limit persistence | `QuizSession.deadline_at`, migration `0004_quiz_acceptance` | timed session test and Alembic upgrade | PASS | Request-time enforcement only, as approved for local MVP |
| Deadline enforcement | `QuizService._enforce_deadline` | boundary, expiration, idempotency tests | PASS | No background expiry worker by design |
| Remaining-time recovery | session response `remaining_seconds`, Practice countdown | timed service test and frontend build | PASS | Client display depends on server polling at expiry |
| Safe plain text/Markdown/list/code prompt rendering | `SafeQuestionPrompt` | frontend renderer test, React escaping | PASS | Markdown is intentionally lightweight and does not interpret raw HTML |
| Mathematical notation | inert prompt text | code/build verification | PARTIAL | Full LaTeX/MathML rendering is deferred and must be scheduled before Phase 5 Course Learning |
| Document regression | existing document parser/API tests | full backend suite | PASS | Existing accepted PDF/PPTX limitations remain |
| Migration preservation | Alembic `0003` and `0004` | upgrade from `0002_documents`, preservation test | PASS | SQLite is the exercised database |

### Time-limit enforcement verification

Timed sessions persist `started_at` and `deadline_at`. The server clock is authoritative through `QuizService._now`. Session retrieval, answer recording, result retrieval, and submission enforce the deadline. Expired sessions are finalized as `EXPIRED`, retain saved answers, reject edits, and return the same result on repeated submission. Untimed sessions have no deadline and remain unaffected. The frontend displays a countdown and refreshes the server session at the boundary.

### Assessment correctness verification

Correct, incorrect, unanswered, pending, and zero-point paths are represented separately. Pending manual assessment is never counted as incorrect. A result containing pending items returns `is_final=false`, `score_status=PENDING_REVIEW`, and no percentage. Unsupported scoring policies are rejected by schema validation. AI grading remains deferred to Phase 5.

### Rendering and security verification

The prompt renderer uses React text nodes, list elements, inline code, and fenced-code blocks. Raw HTML, scripts, and embedded code are not executed. Mathematical notation remains inert text and is explicitly documented as deferred. Assessment-mode session responses omit answer specifications, correct identifiers, correctness feedback, and explanations before submission. Completed result responses disclose outcomes only after server-side finalization. This boundary is appropriate for the approved single-user local MVP and is not production examination security.

### Migration and verification results

- `pytest -q` — exit 0, **29 passed**, 1 framework warning.
- `python -m compileall -q backend/app` — exit 0.
- `ruff check backend/app backend/tests` — exit 0.
- `alembic upgrade head` from `backend` — exit 0, head `0004_quiz_acceptance`.
- Upgrade from `0002_documents` to `head` — exit 0, existing document and generation-job rows preserved.
- `npm run typecheck` — exit 0.
- `npm run lint` — exit 0.
- `npm test -- --run` — exit 0, **4 files and 10 tests passed**.
- `npm run build` — exit 0.
- Existing document processing regression tests — included in the 29-test backend suite and passing.

### Documentation and Git status

- `AGENTS.md` now documents feature-branch workflow, mandatory verification, merge/phase gates, and pull-request permission failure handling.
- `DEVELOPMENT_STATUS.md` reflects the approved `main` baseline, the current feature branch, migration head, test counts, and the manual PR blocker.
- The pull-request integration returned HTTP 403 `Resource not accessible by integration`. No further automated PR attempts will be made. Manual PR creation is required.
- Latest implementation correction commit: `35fa88f`. Final acceptance report commit: `ddb29a2`. Both are pushed to `origin/feat/phase-3-quiz-engine` without force-push.

### Recommendation

**CONDITIONAL GO.** The focused acceptance corrections and verification pass. The remaining conditions are manual pull-request creation/review, explicit owner approval before merging into `main`, and scheduling full mathematical rendering before Phase 5 Course Learning. Phase 4 remains unauthorized.



## Amendment — Phase 3 Owner Approval and Manual Merge — 2027-01-02

**APPROVED and CLOSED.** The owner manually merged [PR #1](https://github.com/maianh183/StudyForge/pull/1) at `9fb19a1993b171a60e8947c968accf971af75b6f` with parents `d07a4db` and `0208872`. The clean local repository at `D:\Code\StudyForge` fast-forwarded to origin/main. The tree diff against the accepted second parent was empty. The earlier HTTP 403 no longer blocks closure.

All checks below exited 0 on the merged tree, using isolated SQLite databases.

- From root, `python -m pytest -q` passed 29 tests including migration preservation, with one Starlette multipart deprecation warning. `python -m ruff check backend/app backend/tests backend/alembic/versions` and `python -m compileall -q backend/app` passed.
- From backend, `python -m alembic upgrade head` and `python -m alembic current` reached `0004_quiz_acceptance`. A Python FastAPI TestClient smoke run returned 200 for GET health, ai/providers, documents and quiz/definitions under /api.
- From frontend, `npm run typecheck`, `npm run lint`, `npm test` (10 tests across four files) and `npm run build` passed.

Phase 4 is authorized after this documentation commit synchronizes. PDF table verification precedes vocabulary extraction. No Phase 4 merge or Phase 5 work is authorized.

# Phase 4 — Vocabulary Learning — 2027-01-02

## 1. Executive summary

**GO for owner review.** The local workflow imports real structured data, lets learners correct entries and produces deterministic practice in four directions. Direction-specific mastery and vocabulary review use finalized shared assessments. All mandatory verification gates passed. The branch awaits a manual PR and owner decision. No Phase 4 merge or Phase 5 implementation took place.

## 2. Baseline and objective

The owner accepted PR #1. Post-merge checks passed on `9fb19a1`. Documentation-only commits `ecdc445` and `35709f7` synchronized closure to main. The clean feature branch fast-forwarded to that baseline before any implementation. The first milestone verified PDF tables before vocabulary extraction began. The objective was a document-to-practice workflow without a provider dependency or parallel quiz engine.

## 3. Requirements traceability

| Authorization | Implementation and evidence | Actual result | Status and limits |
|---|---|---|---|
| §§1–3 closure and branch | Git parents and tree comparison, preceding owner amendment, remote refs | Approved Phase 3 tree retained. Phase 4 starts at `35709f7` | PASS |
| §§4–5 PDF | `documents/parsers/pdf_parser.py`, `test_pdf_tables.py`, browser B | Two pages, header candidate, missing cell, multilingual values, rectangles and outside text recovered. Unsupported layouts preserve text and warn | PASS for ruled text grids |
| §§6–7 normalized inputs | `vocabulary/extraction.py`, `test_document_import`, paste test | XLSX, CSV, DOCX, PDF and delimited text share one projection | PASS, no OCR |
| §§8–10 persistence and mapping | `models.py`, `schemas.py`, `0005_vocabulary.py`, paste and mapping tests | Optional columns, alternate values, no header, duplicate flags, validation, selection and corrections verified | PASS, bounded imports |
| §11 management | `collections.py`, management and history tests | Create, search, filter, edit and delete preserve recorded quiz outcomes | PASS |
| §§12–15 question generation | `generation.py`, `quiz/assessment.py`, ambiguity, normalization, language and fallback tests | Four directions, real compatible distractors, accepted alternatives, repeatable templates, exact Unicode checks and typing fallback | PASS, known alternatives only |
| §§16–17 configuration and reuse | `PracticeConfig`, `QuizService`, mixed configuration and snapshot tests | Group, entry, mode, order, count and format controls route into saved shared definitions and sessions | PASS, bank limit 500 |
| §§18–19 mastery and review | `mastery.py`, end-to-end and edit tests | Replayed submit leaves counts unchanged, unanswered items omitted, weak and recent filters verified | PASS |
| §20 REST | `vocabulary/api.py`, TestClient fixtures and injected rollback | Validation, collection ownership of entry IDs, eligible count, filtered mastery and atomic definition creation | PASS, local single user |
| §21 interface | `Vocabulary.tsx`, `vocabularyApi.ts`, `vocabulary.css`, shared `App.tsx`, component tests and Edge | Library, reviewable import, editing, live counts, player recovery and results worked | PASS, no formal accessibility audit |
| §§22–24 verification | Sections 7–8 below | Five real browser workflows, full automated suites, migration and build checks passed | PASS |
| §§25–27 scope and delivery | Diff review, README, status, Git verification | Verified branch pushed. No excluded producer or provider calls | PASS for implementation, manual PR required |

## 4. Documents and import behavior

The original [PyMuPDF](https://github.com/pymupdf/PyMuPDF) dependency provides line-based table detection and page coordinates. [pdfplumber](https://github.com/jsvine/pdfplumber) was considered as a separate MIT-licensed table parser. Using PyMuPDF retained the installed PDF stack and avoided another parser and coordinate conversion. No licensing change is claimed. Review PyMuPDF's AGPL or commercial terms before distribution. Only the existing library was exercised.

Strict line detection accepts rectangular grids with explicit cell boundaries. Empty outlined cells remain empty strings. Table and cell geometry, page number, first-row candidates and surrounding text are retained. Text spans starting inside detected tables are excluded from ordinary paragraphs. Merged or unruled layouts are unreliable. Borderless and shifted-column fixtures retained text with warnings. No OCR or cross-page joining is attempted. Previously processed documents keep their old blocks.

Header suggestions match English, Japanese and Vietnamese aliases in the first ten rows. The user can change the header, choose none, map or ignore fields, and inspect original cells. Preview flags missing fields, irregular width, unmapped columns and exact repeated raw rows. A word plus one reading or meaning is required. The UI initially deselects flagged rows. The user can correct, retain or exclude them. No automatic merging or language conversion occurs.

## 5. Data and architecture

- Alembic `0005_vocabulary` adds collections and entries with stable IDs, validated JSON fields, timestamps, source snapshots and entry revisions. Readings, meanings and tags are ordered arrays. Per-entry languages may override collection defaults. Import saves row number, original cells and document/table provenance.
- Question links index immutable template fingerprints, entry revisions and directions. Quiz links cache definition fingerprints. Editing retires stale definitions using a general archive flag. New starts and retakes on retired definitions are blocked. Active snapshots, submitted results and historical provenance survive edits and deletion.
- The quiz service supports caller-owned transactions for generation. An injected failure at definition creation rolled back question inserts. Session selection, randomization, answer storage, deadlines, finalization, results and retakes stay in the existing quiz module. The shared player restores server state from its URL. Only saved answers survive refresh.

## 6. Assessment, mastery and review

For WORD_TO_READING and WORD_TO_MEANING the prompt is the word. READING_TO_WORD and MEANING_TO_WORD use the first listed reading or meaning. One template per eligible entry and direction is considered. An index over all known prompt variants in compatible languages includes valid answers outside the selected subset. Homophones, distinct meanings of one word and shared translations remain separate entries. All known valid alternatives are accepted for typing and excluded from wrong choices. No context is invented.

Choices use the shared single-choice contract. The seeded generator removes normalized duplicates, favors labels near the correct answer in length, and chooses up to three other real values of the same kind. Two or three options are allowed. Without safe distractors the question becomes typing with a warning. Missing directions are skipped with a reason. Mixed format alternates choice and typing before session randomization. The seed controls templates for stable entries. The engine independently shuffles each session. NFC, whitespace collapse and optional case sensitivity preserve accents and script distinctions. There is no fuzzy matching.

Mastery is a grouped read of durable finalized assessment rows joined to current entry revisions. The aggregate exposes attempts, correct and incorrect counts, accuracy and last attempt, success and error timestamps. Unanswered and pending items are excluded. Repeated submissions reuse the same results. Word, reading, meaning or entry-language changes start a new revision. Notes, tags and grouping retain history. Weak means below 75% with at least one graded attempt. Review can target any earlier error, an error in the last seven days or weak directions, combined with collection, direction, entry and lesson selections. Creating review practice never resets counts.

## 7. Verification commands and results

All commands below exited 0. Test databases, synthetic files and browser storage were isolated from user data.

| Location | Command or check | Result |
|---|---|---|
| Root, before extractor | `python -m pytest -q backend/tests/test_pdf_tables.py backend/tests/test_documents.py --tb=short` | 12 passed |
| Root | `python -m pytest -q` | 46 passed, including document and quiz regression tests. One Starlette multipart deprecation warning |
| Root | `python -m ruff check backend/app backend/tests backend/alembic/versions` | Passed |
| Root | `python -m compileall -q backend/app` | Passed |
| Backend with temporary DATABASE_URL | `python -m alembic upgrade head` and `python -m alembic current` | Fresh SQLite reached `0005_vocabulary (head)` |
| Root | `python -m pytest -q backend/tests/test_migrations.py backend/tests/test_vocabulary.py --tb=short -x` | 16 passed at that checkpoint. Subsequent language/provenance test included in full suite |
| Backend | Python FastAPI TestClient GET under /api for health, ai/providers, documents, quiz/definitions and vocabulary/collections | Five HTTP 200 responses |
| Frontend | `npm run typecheck` and `npm run lint` | Both passed, no ESLint warnings |
| Frontend | `npm test` | 15 tests passed in five files, including five mocked Vocabulary component tests |
| Frontend | `npm run build` | Vite built 27 modules |
| Root | `git diff --check main...HEAD` | Passed on implementation |

The migration suite verified fresh installation, pre-existing ORM tables, document and generation-job records from revision 0002, and populated revision 0004 quiz, session and assessment rows. The legacy definition remained active and its 100% assessment was unchanged. SQLite foreign-key inspection found no violations. PostgreSQL was not tested.

## 8. End-to-end evidence

A temporary Node Playwright Core script ran headless Microsoft Edge against local Vite and Uvicorn on loopback, with a new SQLite database and temporary document directory. The final run exited 0. These were browser interactions against the real API. Vitest uses mocked fetch separately. Backend fixtures use the FastAPI test client.

| Scenario | Observed outcome |
|---|---|
| A — XLSX | Uploaded Japanese/Vietnamese workbook, checked mapping, imported the complete row and submitted all four directions. One deliberate error yielded 75%. Direction counts appeared after returning to the collection. API tests also verified eight distinct entry/direction aggregates for two corrected entries. |
| B — PDF | Uploaded a two-page ruled PDF, selected the second table and verified the meaning mapping. Four correct typed answers yielded 100%. The result source showed page 2. |
| C — Ambiguity | Pasted three entries. For はし the answer 箸 was accepted for the selected 橋 entry. Choice practice omitted 箸, retained 猫 and graded 橋 correctly. API tests also covered homographs and shared translations. |
| D — Persistence | Reloaded after saving がっこう, restarted the test API on the same database, reloaded again and found the answer and saved count restored. Submission, collection and mastery retrieval succeeded. |
| E — Review | Incorrect review selected only the missed direction, scored 100% after correction and left the original session URL at 75%. |

The collection view also fit a 390-pixel viewport without page overflow. This was a layout check, not an accessibility certification.

## 9. Risks, limits and scope

- Bounds are 50 tables in 2,000 blocks, 500 rows per table, 100 columns, 20,000 cells per table, 500 entries per collection and 500 questions per bank. Larger candidate sets use a fixed or seeded subset before shared selection. Split large imports. One collection import takes one source table.
- Check source previews. Plain text uses one record per line and an inferred delimiter. Vertical bars separate alternatives. Ambiguous PDF geometry, unknown synonyms and incomplete source data still require learner review.
- Derived aggregates avoid double writes but may need indexing or caching for large histories. Current processing is synchronous. The single-user database retains historical content even when a collection is removed. Retired quizzes are excluded from new practice. Keep result links for historical access.
- No unrelated application redesign, live AI, OCR, generated course content, authentication, speech, scheduling, analytics platform or distributed workers were introduced. Math typesetting and manual grading remain deferred. No mandatory scope deviation identified.

## 10. Git milestones and review

Branch `feat/phase-4-vocabulary-learning` starts at `35709f7`. PDF work is `dbc1c69`, import and persistence `8af4849`, shared generation and mastery `0e417c4`, frontend and player `772c78d`, and final implementation and verification `bf460e6c174890d94cdee862ea77505ba78f99ee`. The official remote reported this implementation SHA and unchanged main before this report was appended.

One Phase 4 PR creation request returned HTTP 403, `Resource not accessible by integration`. No retry was made. [Create the manual PR](https://github.com/maianh183/StudyForge/compare/main...feat/phase-4-vocabulary-learning?expand=1). The owner should review the documented import bounds, grading policy and retention behavior, then decide whether to approve the feature and authorize its merge. Phase 5 requires separate authorization.

**Owner decision pending.** The recommendation is GO for review. No merge is implied.

## Amendment — Phase 4 Owner Approval and Manual Merge — 2027-01-02

**APPROVED and CLOSED.** The owner merged [PR #2](https://github.com/maianh183/StudyForge/pull/2) at `f776334570081ea284a6c582b42629dd89c20be0`, parents `35709f7` and `c2ffe33`. The tree matches the feature tip exactly. Local main fast-forwarded to origin/main from a clean working tree. The historical PR permission error is resolved for this milestone.

All post-merge gates exited 0 on that tree. From root, `python -m pytest -q` passed 46 tests with one Starlette multipart warning. `python -m ruff check backend/app backend/tests backend/alembic/versions` and `python -m compileall -q backend/app` passed. From backend, `python -m alembic upgrade head` and `python -m alembic current` reached `0005_vocabulary` on temporary SQLite. FastAPI TestClient returned 200 for health, ai/providers, documents, quiz/definitions and vocabulary/collections under /api. From frontend, `npm run typecheck`, `npm run lint`, `npm test` (15 tests) and `npm run build` passed. The owner authorized Phase 5 on a separate branch.

## Phase 5 — Course Learning and Real AI Integration — 2027-01-02

**Recommendation — CONDITIONAL GO for owner review.** All local acceptance gates passed. OpenAI and Gemini connectivity and actual billing remain **NOT VERIFIED**. No live provider request was authorized or sent. Do not enable paid use on the basis of this report.

### Baseline and requirements traceability

The preceding amendment closes Phase 4. The verified PR #2 merge is `f776334570081ea284a6c582b42629dd89c20be0`. Closure commit `e880a1002564040d391f0b683314ac2ab3ea7ef5` was pushed to main. Development took place in `D:\Code\StudyForge` on `feat/phase-5-course-learning`. [Compare the Phase 5 branch](https://github.com/maianh183/StudyForge/compare/main...feat/phase-5-course-learning?expand=1).

| Milestone and owner sections | Commit | Implementation and evidence |
| --- | --- | --- |
| 5A · §4 | `2b3552f` | Reproduced 12 failing regression cases before correction. Effective inherited language changes now revise affected entries. Explicit overrides and prior assessment history survive. Case-sensitive NFC comparison covers ambiguity, accepted alternatives, distractors and typing. Validation rejects invalid option references, nested collections, wrong scalar types, boolean numbers, non-finite numbers and malformed blanks. 36 focused tests passed after correction. |
| 5B · §5 | `eb1d0e3` | Shared React Markdown, remark-gfm, remark-math, rehype-katex and rehype-highlight renderer. Raw HTML is skipped, images reduced to text, links restricted to HTTP(S), KaTeX trust disabled and expansion bounded. Tests cover malformed math, unsafe content, Unicode, tables, code and citations. Used by quizzes, lessons and review. |
| 5C · §§6–8 | `34ca72e` | Extended provider contracts, routing and GenerationJob. Added usage and policy storage, settings, explicit connectivity tests and recovery. Initial 19 provider/router checks passed. Further boundary and cancellation tests landed in 5H. |
| 5D · §§9,15–16 | `aae1144` | Course library, multi-document selection, ordered proposals, source assignments and approval. Versioned course aggregates store chapters and lessons by stable IDs after approval. CourseSource links guard document deletion and reprocessing. Invalid references fail before persistence. |
| 5E · §§10,15 | `c345f09` | Structured objectives, prerequisites, definitions, explanations, examples, supplemental material, limitations, summaries and source blocks. On-demand single and chapter drafts, preview, publish, user edits, completion and revision history. Reopen and regeneration tests passed. |
| 5F · §§11–12,15 | `b5aa9aa` | Independent source extractor and supplemental producer. Review, edit, approve, reject, regenerate, filter by scope, difficulty, type and origin. Reuses Question Bank, QuizService, timed practice and assessment sessions, retakes and snapshot results. 28 focused backend checks passed. |
| 5G · §§13–15 | `65854e9` | Pending queue, bounded manual and proposed scoring, accept or correct, audit revisions, recalculation, feedback and failure retention. Six review and migration tests plus three player and review checks passed. |
| 5H · §§16–22 | `a4c50d3` | Persistent upgrade fixture, batched long-source contexts, privacy guards, reproducible Edge suite and frontend integration tests. A repeat browser run caught an extra course read overwriting a rapid rename. Removed that read and added a regression assertion. Final browser, unit and build checks passed. |

### Provider contracts, routing and usage

HTTPX was already a backend dependency. Fixed REST hosts allow explicit timeout, no redirects, no environment proxy, isolated HTTP mocks and a shared error vocabulary. OpenAI uses the [Responses API](https://developers.openai.com/api/docs/quickstart) and [strict JSON Schema](https://developers.openai.com/api/docs/guides/structured-outputs). Gemini uses [generateContent](https://ai.google.dev/api/generate-content) with [structured output](https://ai.google.dev/gemini-api/docs/structured-output). Credentials are backend environment values only. No model identifier is assumed. Select a currently supported model and verify compatibility before use.

Both adapters implement text and structured output. Mock operates offline. A key alone never establishes operational status. Status exposes capabilities, model, tasks, configuration, enablement, verification in this process, cooldown and unsupported-model failures. Model-specific limits are unknown unless supplied externally. Local context and output limits are application caps.

Manual selection overrides task routing. Otherwise task preference precedes the default provider and ordered fallbacks. External use needs explicit data and charge consent for each selected provider. External fallback also requires paid fallback authorization. Tests simulate a rate-limited primary, a retry and authorized secondary success, then block the secondary independently by disabling paid fallback or withholding consent. Permanent invalid requests and safety refusals stop. Transient failures use bounded exponential delays and Retry-After. Longer waits open cooldown. Malformed, empty, refused, truncated and invalidly grounded responses cannot become successful course content. Invalid structured output can retry within the configured attempt bound. There is no uncontrolled repair loop.

Each external attempt reserves against cumulative request and USD caps before network I/O. Rate configuration uses an owner-entered upper USD rate per million tokens. The input estimate counts UTF-8 bytes and schema/instruction overhead, plus an output allowance. Reported totals replace estimates for cost calculation. Missing usage stays unknown with reservation retained. Usage rows retain provider, model, task, job, available token counts, estimate, currency, latency, retry, fallback, status and time. No quota or token counts are invented. Billing, discounts, provider tokenization and hidden reasoning may differ. These local controls cannot guarantee a provider invoice.

### Persistence, grounding and integrity

- One synchronous generation slot per local process. Job states are PENDING, RUNNING, COMPLETED, COMPLETED_WITH_WARNINGS, FAILED, CANCELLED and INTERRUPTED. Fingerprints include task, related IDs, content, schema and routing inputs. Validated output is stored on the job and referenced by job ID. Successful retries can reuse cached content. Explicit regeneration bypasses it. A cancellation cannot recall an in-flight HTTP request. Startup identifies unfinished Phase 5 jobs. Retry via the original action. Attempts commit before external I/O. No distributed worker was introduced.
- Normalized block selection preserves document order, section headings, table rows and identifiers. Bounded batches carry heading context through long sections. Repeated passages remain separate and are flagged for review. Automatic outlines must cover the supplied identifiers in order without mixing unrelated documents in one chapter. Lesson and exercise identifiers must belong to their assigned scope. Source text and learner responses are untrusted JSON data separated from system instructions. No tools, raw file paths, API credentials or arbitrary execution are supplied. Simple sensitive-pattern checks provide limited additional protection. Inspect material before sharing. Valid IDs cannot prove semantic truth.
- Draft outlines support renaming, reordering, addition, removal and source changes. Approval precedes lesson generation. Replacing a published lesson preserves previous versions. Deleting a course removes its aggregate and source links and archives its quiz definitions. Approved questions, historical sessions, results and local generation/review records remain. Retained data may contain personal material. This is a trusted single-user workspace with authoring access. Learner session responses enforce disclosure policy. There is no exam-grade access separation.
- Source extraction prioritizes explicit labeled and numbered records with option lines, answer and explanation markers. Missing or unreliable keys require validation and human approval. Generated exercises use approved chapter context and published content when present. Supplemental drafts identify provider and key provenance. Duplicate normalized prompts are filtered. The nine supported course types are SINGLE_CHOICE, MULTIPLE_CHOICE, TRUE_FALSE, SHORT_ANSWER, FILL_IN_THE_BLANK, NUMERICAL, ESSAY, CODE_ANALYSIS and CODE_WRITING. Matching and ordering remain existing secondary contracts. Source questions take precedence in mixed pools.
- Deterministic assessment remains local. Submitted open answers can receive proposals only on explicit request. Suggestions include bounded points, criteria, strengths, gaps, explanation and uncertainty. Proposals never finalize results. Failed suggestions preserve pending status. Review records retain provider, model, rubric, decision and points. Manual awards recalculate aggregate points and percentage in one transaction with distinct correct, partial, incorrect, unanswered and pending outcomes. No final percentage with pending answers. Mock measures reference-token coverage only and abstains without reference material. No learner code is run or certified.
- Alembic `0006_generation`, `0007_courses`, `0008_reviews` extend `0005_vocabulary`. A populated 0005 fixture imported an XLSX, submitted vocabulary practice and preserved a legacy job. The upgrade compared document, block, collection, entry, quiz, session snapshot, assessment and item rows and checked identical mastery and result API responses. Fresh upgrade, existing foundation and older upgrade paths passed. Tests used temporary databases.

### Verification record

| Command and location | Observed result |
| --- | --- |
| Root · `python -m pytest -q --tb=short` | 91 passed. One pending deprecation warning from Starlette multipart import. |
| Root · `python -m ruff check backend/app backend/tests backend/alembic/versions` and `python -m compileall -q backend/app` | Both passed. |
| Backend · `python -m alembic upgrade head` and `python -m alembic current` | Fresh SQLite reached `0008_reviews (head)`. |
| Backend · FastAPI TestClient GET under `/api/` | All ten returned HTTP 200. health, ai/providers, ai/settings, ai/jobs, ai/usage, courses, quiz/reviews, documents, quiz/definitions and vocabulary/collections. |
| Frontend · `npm run typecheck`, `npm run lint`, `npm test`, `npm run build` | All passed. 21 tests across eight suites. Vite warned about a 923.49 kB minified JS chunk, 276.84 kB gzip. |
| Root · `node scripts/phase5.cjs` | Headless Microsoft Edge with local Vite and FastAPI, isolated SQLite, synthetic sources and MockProvider. Final run exited 0. |
| Root · `python -m pytest -q backend/tests/test_generation.py` (included in full suite) | Scenario D and both real adapter contracts exercised through mocked HTTP. No live requests. |

Browser A uploaded chapter text, edited and approved the outline, displayed KaTeX and source references, published and completed a lesson. B extracted a keyed exercise and scored 100% in the chapter quiz. C generated a supplemental question and scored 100% in a mixed course final. E submitted an essay, verified pending status, requested mock feedback, manually corrected to 50% and reloaded historical results. F seeded an interrupted RUNNING job in isolated storage, restarted the API, verified INTERRUPTED and retried without duplicate lesson jobs. This simulates interrupted state, without terminating a paid request. G imported XLSX vocabulary, restored a four-direction session across refresh and restart, scored 75%, reviewed an error at 100% and preserved the original 75%. Scenario D is backend integration coverage. It did not contact live services.

### Acceptance limits and decisions

Local functionality and all required gates passed. No critical issue remains known from these checks. Real connectivity, model-specific schema behavior, actual token accounting and billing are **NOT VERIFIED**. The owner must decide whether to authorize a separate charge-limited verification for each provider. Follow [the exact procedure](README.md#external-provider-configuration-and-verification) with approved synthetic data, one provider at a time, no fallback or retries, confirmed limits, explicit connection test, course and review checks, usage reconciliation and disablement afterwards.

The design uses versioned ordered chapter/lesson values inside a course instead of separate tables. The source parser targets common labeled formats. It cannot guarantee reconstruction of complex layouts. Mock templates demonstrate mechanics only. Human verification remains essential for factual accuracy, keys and grades. Large inputs may need splitting. The generation slot is local and synchronous. No external authorization, grading automation, generalized learning analytics or Phase 6 work is implied. Deferred items remain first-reading/meaning reverse prompts, Vocabulary component size, borderless and merged-cell PDF tables, advanced OCR, synchronous document processing and advanced spaced repetition.

Owner review is required for acceptance and any merge. Review the retention policy, limited source extraction formats and manual grading workflow. Phase 6 requires separate authorization.

### Delivery amendment — 2027-01-02

The feature branch and report through `9400f8268412a8ed505319a4d8d8592f79c9d38f` were pushed and verified against origin. A filename and common credential pattern check of the working files and 278 blobs reachable from that tip found no matching sensitive artifacts. This is a limited pattern check. GitHub rejected the single pull request creation attempt with HTTP 403, “Resource not accessible by integration”. No retry was attempted. [Open the manual comparison to create the PR](https://github.com/maianh183/StudyForge/compare/main...feat/phase-5-course-learning?expand=1). Main remains at `e880a10`. No merge was performed.

## Amendment — Phase 5 Owner Approval and Manual Merge — 2027-01-02

**APPROVED and CLOSED for local implementation.** GitHub confirms [PR #3](https://github.com/maianh183/StudyForge/pull/3) was merged into main at `080f13bb48c89326b45d64253ab8d53aa61a4000`. Parents were `e880a10` and `b049e70`. The merge tree matches the reviewed feature tip exactly. Local main fast-forwarded cleanly. The manual merge resolves the historical PR permission issue for Phase 5.

Post-merge verification exited 0. Root `python -m pytest -q --tb=short` passed 91 tests including populated migration preservation, with one Starlette multipart warning. Ruff and compileall passed. Fresh Alembic upgrade and current reached `0008_reviews`. The ten API smoke checks listed above returned 200. Frontend typecheck, lint, 21 tests and production build passed with a JS chunk size warning. `node scripts/phase5.cjs` passed in Edge with temporary SQLite including restart and vocabulary checks. Live OpenAI and Gemini remain **NOT VERIFIED**. The owner accepts this limitation for continued local development and authorizes Phase 6 on a separate branch. No billable API use is authorized.
