# Development status

## Approved baseline
Phases 1, 1.1 and 2 are complete. Phase 3 — Shared Quiz Engine is **APPROVED and CLOSED**. The owner merged [PR #1](https://github.com/maianh183/StudyForge/pull/1) at `9fb19a1993b171a60e8947c968accf971af75b6f`. Its tree matches the accepted branch tip. The earlier connector permission error is resolved for this milestone by the manual merge.

The repository root is `D:\Code\StudyForge`. The official [repository](https://github.com/maianh183/StudyForge) uses `main`. The foundation includes provider contracts, document processing and deterministic quizzes. The post-merge gates passed with 29 backend tests, 10 frontend tests and migration head `0004_quiz_acceptance`. See [the verification record](PHASE_REPORTS.md).

## Roadmap and limitations
- Phase 4 is authorized on `feat/phase-4-vocabulary-learning`. Verify text PDF tables first, then build vocabulary import, practice, mastery and review.
- Schedule full mathematical rendering before Phase 5 Course Learning. Manual assessment and AI-assisted assessment remain deferred to Phase 5.
- Phase 6 covers broader tracking and review. Synchronous extraction, limited PPTX support, no OCR, basic pagination and local single-user operation remain limitations.
- No active Phase 3 blocker. Future phase merges and Phase 5 implementation require separate owner approval.

## Phase 4 progress
The branch starts at `35709f7`. The existing PyMuPDF parser now preserves ruled tables and page positions. All 12 document and PDF fixture tests passed before vocabulary extraction began. Borderless and ambiguous pages require manual review.

Collection import, editing, deterministic generation, shared assessment links and direction-specific review are implemented. The focused vocabulary and quiz suites passed 18 tests. Browser and full migration verification are pending.
