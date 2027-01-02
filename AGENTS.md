# Coding agent instructions

1. Read `PROJECT_CORE.md` before significant changes.
2. Read `DEVELOPMENT_STATUS.md` before coding.
3. Read `PHASE_REPORTS.md`, especially the latest phase report and unresolved review decisions, before beginning a new development phase.
4. Inspect existing implementations before adding components.
5. Follow established architecture and conventions.
6. Avoid duplicating functionality.
7. Preserve backward compatibility where reasonable.
8. Run relevant tests after changes.
9. Update documentation when needed.
10. Never silently change approved requirements.
11. Report incomplete functionality, limitations, and technical debt honestly.
12. After completing a phase, update `DEVELOPMENT_STATUS.md`, append a report to `PHASE_REPORTS.md`, present the review summary, and wait for explicit project-owner approval before starting the next major phase.
13. Before phase completion, run backend tests, API smoke checks, Python compilation, Alembic migration verification, frontend type-checking, frontend tests, and the frontend production build.
14. Use Alembic migrations for schema changes. Do not restore automatic startup table creation as a substitute for migrations.
15. For document-processing phases, run `ruff check app tests`, `npm run lint`, parser fixtures, migration checks, backend tests, frontend tests, type-checking, and the production build before phase completion.

## Phase-based feature branch workflow

- Create or switch to the approved phase feature branch before implementation, and keep `main` as the approved baseline.
- Make incremental, meaningful commits. Do not merge into `main` without explicit project-owner approval.
- Do not begin the next major phase without explicit project-owner approval.
- Before phase completion, run backend tests, API smoke checks, Ruff, Python compilation, Alembic migration verification, frontend tests, TypeScript type-checking, ESLint, and the production build where applicable.
- If pull-request creation fails because of GitHub permissions, record the HTTP error, stop retrying, push the feature branch, and report that manual pull-request creation is required.
