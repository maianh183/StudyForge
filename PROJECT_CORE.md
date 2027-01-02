# StudyForge Project Core

## Overview
StudyForge is a local-first, AI-assisted learning application that turns user-provided documents into structured courses and vocabulary practice. It emphasizes source-grounded learning, active recall, and reusable learning material.

## Objectives and users
The product serves university students, independent learners, language learners, exam candidates, and people studying technical or professional subjects from their own documents. The MVP must provide a usable end-to-end foundation for document management, course learning, vocabulary learning, quizzes, progress, and review.

## Product principles
- Document-first and source-grounded learning.
- Progressive structure with user control over generated content.
- Active recall and targeted review.
- Deterministic algorithms whenever semantic AI is unnecessary.
- Transparent labeling of extracted, template-generated, AI-generated, and user-created content.
- Minimal unnecessary AI usage.

## Functional requirements
The full requirements are maintained in the original project brief. The MVP includes document upload and extraction, source references, course structure and lesson generation, exercise extraction and generation, vocabulary table extraction and editing, four vocabulary directions, a shared quiz engine, deterministic grading, basic AI-assisted assessment, quiz history, progress, mastery, and incorrect-answer review.

Supported inputs are PDF, DOCX, PPTX, TXT, XLSX, CSV, pasted text, and pasted tabular data. Text-based PDF, DOCX, TXT, XLSX, and CSV extraction are prioritized. Unsupported or untested extraction capabilities must be reported honestly.

## Core modules
Documents, courses, vocabulary, quiz, assessment, progress, review, AI integration, and application settings.

## Document processing contract
Document processing is an independent pipeline for validation, safe storage, parser selection, structured extraction, normalization, source-reference preservation, persistence, and preview. Its normalized content blocks preserve order and distinguish headings, paragraphs, lists, tables, code, formulas, image references, page or section boundaries, and unknown content. Course and vocabulary modules consume this representation without coupling to format-specific parsers or AI providers.

## Architecture
StudyForge is a modular monolith. The backend is FastAPI with Pydantic schemas and SQLAlchemy persistence. The frontend is React + TypeScript + Vite with React Router and a small typed API client. SQLite is the default database, with PostgreSQL-compatible SQLAlchemy models as a future deployment option.

## Multi-provider AI architecture
AI access goes through a common `AIProvider` interface and `AIProviderRouter`. Adapters are isolated behind the interface. The initial implementation includes Mock, OpenAI-compatible, and Gemini-compatible adapters. Credentials stay on the backend.

The interface covers text generation, structured output generation, document analysis, capability detection, availability checks, normalized errors, token usage, and estimated cost. Provider-neutral Pydantic schemas are validated before generated data is persisted.

The router supports manual selection, priority routing, task-based routing, bounded retries, cooldown/circuit-breaker behavior, and automatic fallback. Paid-provider fallback requires explicit authorization. Safety-policy failures and permanently invalid requests are never bypassed by fallback. Usage records capture provider, model, task, tokens, cost when available, latency, status, fallback events, and normalized error category.

Task categories are DOCUMENT_ANALYSIS, COURSE_STRUCTURE_GENERATION, LESSON_GENERATION, EXERCISE_EXTRACTION, EXERCISE_GENERATION, VOCABULARY_EXTRACTION, ANSWER_VALIDATION, and AI_ASSISTED_ASSESSMENT. Vocabulary question generation and deterministic grading remain independent of AI providers.

## Data model direction
Stable relational identifiers will back documents, source references, courses, chapters, lessons, vocabulary collections and entries, questions/options, quizzes/sessions/answers, assessments, progress, mastery, review records, generation jobs, and AI usage. Question origin values are SOURCE_EXTRACTED, AI_GENERATED, TEMPLATE_GENERATED, and USER_CREATED.

## UI and security
Primary navigation is Dashboard, Documents, Courses, Vocabulary, Practice, Review, Statistics, and Settings. The UI must be responsive, accessible, content-focused, and honest about loading, empty, error, and unsupported states. Server-side validation, safe file handling, path traversal protection, safe rendering, structured errors, and backend-only secret storage are required. The initial app is single-user local software.

## MVP and future scope
The MVP follows the approved roadmap through stabilization. Advanced spaced repetition, adaptive tutoring, audio/TTS, listening, speech recognition, secure code execution, collaboration, public sharing, authentication, cloud sync, advanced OCR/RAG, native apps, and payments are future scope.

## Acceptance criteria
Every implemented feature is integrated, validated, persisted where required, tested, documented, and honest about limitations. The foundation must run locally without paid AI calls, expose health and provider status safely, and make it possible to extend into document processing, quizzes, and learning workflows without coupling application modules to a vendor SDK.

## Important decisions and constraints
- Prefer a modular monolith over distributed infrastructure.
- Use mock AI in local development and tests.
- Do not introduce Docker, Redis, workers, or microservices without an approved requirement.
- Do not claim OCR, code execution, or production multi-user security in the MVP.
- Preserve backward compatibility and update this document when approved requirements change.

## Development governance and Phase Review Gate
`PHASE_REPORTS.md` is the permanent historical record of completed development phases. After each phase, the team must run relevant verification, update `DEVELOPMENT_STATUS.md`, append a comprehensive report to `PHASE_REPORTS.md`, present an executive summary, identify risks and unresolved decisions, and provide a GO, CONDITIONAL GO, or NO-GO recommendation. The next major phase must wait for explicit project-owner approval. Corrections are appended as dated amendments and historical reports are never overwritten.

## Vocabulary learning contract

Vocabulary consumes normalized document blocks and user-confirmed mappings. Preserve original rows and source references, Unicode distinctions, multiple readings and meanings, and separate entries for ambiguous terms. Deterministic templates cover word to reading, word to meaning and both reverse directions. Use the shared quiz contracts for selection, sessions, scoring, snapshots and history. Derive entry and direction mastery from finalized outcomes, excluding unanswered and pending items. Vocabulary-specific incorrect-answer review stays independent of future generalized analytics. No live AI service is required for this workflow.
