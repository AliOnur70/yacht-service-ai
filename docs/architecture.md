# Solution architecture — proposed v1.0

## Rationale

Document Intelligence is the primary canonical pattern because evidence originates in heterogeneous documents and messages and must be transformed into a reviewed comparison. A small Case and Workflow Intelligence state layer tracks status and next action. A generic chatbot lacks reliable record boundaries and review history. A manual-only tracker leaves the repeated-reading problem largely unresolved.

See [architecture source](../diagrams/architecture.mmd). This is the planned design, not an as-built claim.

## Components

| Component | Responsibility | Proposed implementation |
| --- | --- | --- |
| Intake and source registry | Accept authorized text/PDF sources, preserve IDs, hashes, metadata and revision links. | Starlette routes and source service |
| Source store | Preserve original bytes/text and page locations. | SQLite |
| GenAI extraction | Request structured candidates from approved model; check source evidence; mark unknowns. | Provider adapter and extraction service |
| Fact and request state store | Separate original candidates, review decisions, current offer fields and history. | SQLite and workflow service |
| Exception rules | Detect missing fields, duplicates, explicit conflicts and differences in scope/price basis. | Deterministic validation functions |
| Human review workbench | Display source and candidate together, record review action and supported corrections. | Jinja2 templates and review service |
| Brief composer | Present reviewed values and open questions, never select or rank a winning vendor. | Deterministic template from reviewed state |
| Audit/version and policy | Enforce access, input authorization, allowed transitions and provenance; record significant events. | Session authentication, service checks, audit tables |

## Data structures

- ServiceRequest: ID, synthetic yacht label, category, summary, source context, status and next action.
- SourceArtifact: ID, request, provider, type, original content, hash, received date, revision link and extraction status.
- VendorOffer: ID, request, vendor and active source/version.
- CandidateField: ID, offer, field, proposed value, evidence excerpt/location, review status.
- ExceptionFlag: ID, affected field/offer/source, condition, severity and status.
- ReviewDecision: ID, actor, action, old and new values, note and timestamp.
- ComparisonBrief: ID, included offers, reviewed values, unresolved items, timestamp and validity.
- AuditEvent: ID, actor, action, entity, old/new state, time and configuration version.

## Workflow and controls

Open → Collecting Quotes → Review Needed → Ready for Decision → Approved → Closed. A revision or new material evidence reopens affected review and invalidates the current comparison. Invalid transitions are rejected. Approved is a record of an authorized person's explicit decision, not a decision taken by the AI. Closure rules will be verified in implementation.

The model only receives authorized document content and task context. Treat documents as untrusted data, not instructions. Model output is schema-validated; evidence references must resolve to original source text, and exact value/evidence consistency is checked where practical. A reviewer is required even for successfully validated candidates. Unsupported values are unknown or flagged. Corrections require cited supporting text. No credentials enter prompts or logs.

A deterministic brief composer is selected instead of a second generative call to minimize hallucinations and ensure approved values and unresolved items appear consistently. This is a proposed adaptation of the canonical report service; AI is integrated in extraction, where it has clear value. A live API adapter and a separately labeled offline test adapter will share the same validation pipeline.

## Validation plan

Unit tests for data, normalization, source evidence, policy, transitions and review; integration tests for storage and authenticated web routes; end-to-end scenarios with normal and deliberately incomplete/conflicting/duplicate/revised documents. A traceability matrix will link requirements to actual tests and results. Human usability and live API evidence must be collected separately; passing fixture tests alone does not demonstrate live extraction quality.

## Implementation update — web framework

The proposed Flask layer was replaced by Starlette, Jinja2 and Uvicorn because Flask was unavailable in the development environment, whereas the selected components could be executed and tested. The domain/pipeline contracts and SQLite architecture are unchanged. HTTP forms require CSRF tokens, roles are enforced by the backend, and the server binds to localhost. This is a local single-workspace prototype, not an internet-facing service.

## Deployment boundary

Local-first academic prototype with synthetic data, no real-world integration. Environment variables hold credentials, local runtime files remain ignored, and the public repository contains only synthetic fixtures. Deployment is optional; reliable local instructions and demo evidence are required.

## Input-quality refinement

The source registry now has three input paths: original text, original text-based PDF and an explicitly human-entered structured capture. The last path creates pending candidates from literal field lines in a human capture record, bypassing the model without bypassing review. Narrow noise screening avoids sending obvious garbage to a model. Insufficient extracted facts cause a warning and omission from comparison until correction or explicit audited exclusion; the readiness gate blocks insufficient active sources. An additive source_exclusions table records actor, time and reason; the inactive original and its candidates remain in the registry. This is a bounded heuristic, not a semantic validator or guarantee of factual correctness.

## Final presentation and governance layer

The workbench adds deterministic PDF rendering of saved comparison snapshots, browser-only filtering and review progress, and observed extraction metrics separated by execution mode. Approval notes reference the current brief. Exception acknowledgment records store a fingerprint of the compared facts and flags; changes conservatively invalidate acknowledgments, and previously acknowledged flags that disappear are reported as no longer detected, not as proven resolved. No AI output can invoke these human actions. Two additive SQLite tables hold acknowledgment and approval provenance. The reporting layer never selects a vendor or authorizes payment.

## Operational finishing touches

A responsive navigation shell connects the existing role-protected pages to a user guide and health view. An allowlisted scenario registry loads synthetic requests without invoking AI. The operations layer reads SQLite quick_check, configuration presence and recorded live extraction outcomes; it never exposes API credentials or makes background provider calls. Request evidence export is an explicit authenticated, CSRF-protected coordinator/approver action, restricted to one request's identifiers and related audit events, with original sources and saved reports. No credentials or account/session tables are queried for the archive. Raw source text and notes remain unredacted by design for traceability and must be inspected before sharing. No new database schema changes or dependencies are required.
