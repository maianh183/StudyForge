# Development status

## Approved baseline
Phases 1, 1.1 and 2 are complete. Phase 3 — Shared Quiz Engine is **APPROVED and CLOSED**. The owner merged [PR #1](https://github.com/maianh183/StudyForge/pull/1) at `9fb19a1993b171a60e8947c968accf971af75b6f`. Its tree matches the accepted branch tip. The earlier connector permission error is resolved for this milestone by the manual merge.

The repository root is `D:\Code\StudyForge`. The official [repository](https://github.com/maianh183/StudyForge) uses `main`. The foundation includes provider contracts, document processing and deterministic quizzes. The post-merge gates passed with 29 backend tests, 10 frontend tests and migration head `0004_quiz_acceptance`. See [the verification record](PHASE_REPORTS.md).

## Phase 4 — Vocabulary Learning

Implemented on `feat/phase-4-vocabulary-learning` from the synchronized closure baseline `35709f7`. Implementation through `bf460e6` is ready for owner review. Phase 4 remains unmerged.

- Verified PDF table handling before extraction. Added multilingual import, editable collections, four directions, typed and choice templates, shared session recovery, mastery and incorrect-answer review.
- Alembic head is `0005_vocabulary`. Fresh migrations and upgrades preserving document, generation, quiz and assessment records passed in temporary SQLite databases.
- 46 backend tests, 15 frontend tests, five API smoke checks, Ruff, Python compilation, TypeScript, ESLint and production build passed. Headless Edge exercised scenarios A–E with real local services and synthetic data.
- Limits include ruled text PDFs, synchronous processing, bounded imports, local single-user storage, known alternatives only and retention of historical quiz data. See [README](README.md) and [Phase reports](PHASE_REPORTS.md).

## Next decisions

Review the feature branch and decide whether to merge. No Phase 4 merge or Phase 5 implementation is authorized. Full math rendering remains scheduled before Course Learning. Manual assessment and AI-assisted assessment remain deferred to Phase 5. Broader progress and review remain Phase 6 scope.

The implementation push was verified against origin. The Phase 4 PR request returned HTTP 403, so [open the comparison manually](https://github.com/maianh183/StudyForge/compare/main...feat/phase-4-vocabulary-learning?expand=1). This tooling limitation does not affect the closed Phase 3 milestone.
