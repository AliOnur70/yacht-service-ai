# Development and AI assistance log

This log distinguishes proposed work, executed validation and human review. No tests or stakeholder sessions are claimed unless actually performed.

## 2026-12-01 — design baseline

- Inputs: Assignment 2 design report, CEN 4010 final project instructions, canonical architecture guide and grading criteria. Week 8 lecture and prior CodePath work are references only, not the project baseline.
- AI assistance: ChatGPT proposed the initial README, requirements-to-acceptance mapping, Mermaid diagram and local-first stack.
- Design choice proposed: a small Flask/SQLite app instead of a generic chatbot, with a source-grounded AI extraction stage and deterministic comparison output.
- Trade-off: no unnecessary vector database, autonomous agent tools, or vendor ranking; the document set is small and direct source linkage is more useful.
- Status: design drafts created; student review pending. No implementation or runtime tests yet.
- Next evidence: actual source registry and workflow tests, followed by AI extraction and web integration.

## 2026-12-01 — persistent backend slice

- Implemented SQLite request and text-source registration, source hashes, duplicates and revisions, candidate/review separation, literal source evidence checks, role-based authorization, hashed credentials and sessions, workflow transitions and audit history.
- Added fictional AC-maintenance data and 11 automated backend tests. Executed the suite twice; after adding explicit reviewed evidence and line columns, the final run passed all 11 tests in 2.474 seconds. The published code, tests, fixture and execution log were checked against local Git blob hashes.
- Limitations: manual candidate input for tests, no live API, no original PDF byte storage yet, no completed comparison or web UI. Explicit unresolved fields can currently satisfy the readiness gate; tighten this before final delivery. See backend-validation.md for other outstanding checks.
- AI assistance: ChatGPT generated the implementation and tests and revised the evidence storage design. Student review of the code and project behavior remains pending.
