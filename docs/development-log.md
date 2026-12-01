# Development and AI assistance log

This log distinguishes proposed work, executed validation and human review. No tests or stakeholder sessions are claimed unless actually performed.

## 2026-12-01 — design baseline

- Inputs: Assignment 2 design report, CEN 4010 final project instructions, canonical architecture guide and grading criteria. Week 8 lecture and prior CodePath work are references only, not the project baseline.
- AI assistance: ChatGPT proposed the initial README, requirements-to-acceptance mapping, Mermaid diagram and local-first stack.
- Design choice proposed: a small Flask/SQLite app instead of a generic chatbot, with a source-grounded AI extraction stage and deterministic comparison output.
- Trade-off: no unnecessary vector database, autonomous agent tools, or vendor ranking; the document set is small and direct source linkage is more useful.
- Status: design drafts created; student review pending. No implementation or runtime tests yet.
- Next evidence: actual source registry and workflow tests, followed by AI extraction and web integration.
