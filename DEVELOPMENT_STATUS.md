# Development status

## Approved baseline
Phases 1, 1.1 and 2 are complete. Phase 3 — Shared Quiz Engine is **APPROVED and CLOSED**. The owner merged [PR #1](https://github.com/maianh183/StudyForge/pull/1) at `9fb19a1993b171a60e8947c968accf971af75b6f`. Its tree matches the accepted branch tip. The earlier connector permission error is resolved for this milestone by the manual merge.

The repository root is `D:\Code\StudyForge`. The official [repository](https://github.com/maianh183/StudyForge) uses `main`. The foundation includes provider contracts, document processing and deterministic quizzes. The post-merge gates passed with 29 backend tests, 10 frontend tests and migration head `0004_quiz_acceptance`. See [the verification record](PHASE_REPORTS.md).

## Phase 4 — Vocabulary Learning

Implemented on `feat/phase-4-vocabulary-learning` from the synchronized closure baseline `35709f7`. Implementation through `bf460e6` passed owner review. Phase 4 is **APPROVED and CLOSED** after the owner merged [PR #2](https://github.com/maianh183/StudyForge/pull/2) at `f776334570081ea284a6c582b42629dd89c20be0`.

- Verified PDF table handling before extraction. Added multilingual import, editable collections, four directions, typed and choice templates, shared session recovery, mastery and incorrect-answer review.
- Alembic head is `0005_vocabulary`. Fresh migrations and upgrades preserving document, generation, quiz and assessment records passed in temporary SQLite databases.
- 46 backend tests, 15 frontend tests, five API smoke checks, Ruff, Python compilation, TypeScript, ESLint and production build passed. Headless Edge exercised scenarios A–E with real local services and synthetic data.
- Limits include ruled text PDFs, synchronous processing, bounded imports, local single-user storage, known alternatives only and retention of historical quiz data. See [README](README.md) and [Phase reports](PHASE_REPORTS.md).

## Phase 5
Course Learning and Real AI Integration is authorized on `feat/phase-5-course-learning`. Live billable verification requires separate authorization. No merge or Phase 6 work is authorized.

- **5A** 12 failures reproduced before fixes. All 36 focused regression, vocabulary and quiz tests now pass. Reverse prompts, Vocabulary component size, borderless and merged PDFs, OCR, synchronous document processing and spaced repetition remain deferred.

- **5B** Shared Markdown/GFM, highlight.js and KaTeX renderer. TypeScript, ESLint and 4 focused rendering and practice tests passed.

- **5C** Fixed-host HTTP adapters, task routing, consent, attempt reservations, source preparation, Settings and startup recovery. 19 backend checks and 3 app tests passed plus TypeScript and ESLint. Live OpenAI and Gemini NOT VERIFIED.

- **5D** Persistent ordered chapters and lessons, document guards, library, outline review and job feedback. 7 course and migration checks plus 3 shell tests passed. Invalid output no longer cools down unrelated tasks.

- **5E** Individual and selected chapter drafts, source-linked reader, completion and preserved edits. Four course tests and two renderer tests passed with lint and type checks.

- **5F** Two exercise producers, answer provenance, approval, filtered chapter and final quizzes. All 28 focused course, vocabulary and quiz checks and 2 player tests passed with lint and type checks.

- **5G** Pending review queue, human decisions, grade revisions, aggregate recalculation and bounded suggestions. Six grading and migration tests and three review/player checks passed. Mock demonstrates reference word coverage only.

- **5H** Integration gates passed on 2027-01-02. 91 pytest, 21 Vitest, 10 API checks, Ruff, compilation, migration to 0008_reviews, TypeScript, ESLint, production build and Edge scenarios A–C and E–G. Scenario D passed with simulated HTTP. Corrected a late outline fetch that could overwrite early edits. See README for reproduction and the live acceptance procedure.

**Owner review pending — CONDITIONAL GO.** Verified implementation through `a4c50d3` on `feat/phase-5-course-learning`. The Phase 5 migration head is `0008_reviews`. OpenAI and Gemini are implemented and tested through mocked HTTP. Live connectivity and real billing remain **NOT VERIFIED** pending explicit authorization. No Phase 5 merge or Phase 6 work has started. See [the phase report](PHASE_REPORTS.md) and [verification procedure](README.md#external-provider-configuration-and-verification).

The verified feature branch and review report were pushed. GitHub returned HTTP 403 on the single PR creation attempt. [Manual PR creation is required](https://github.com/maianh183/StudyForge/compare/main...feat/phase-5-course-learning?expand=1).
