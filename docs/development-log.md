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

## 2026-12-01 — document intelligence slice

- Added structured OpenAI Responses API extraction (GPT-4.1 mini), with an explicit external-processing authorization gate, deterministic offline parser, strict field schema, source-line checks, and model/prompt/run logging. Live adapter exercised using mocks; no actual external model response or accuracy claim.
- Added text-based PDF parsing and original byte retention, comparison rules, versioned briefs, and revised-quote invalidation. Rejected image-only and unreadable PDFs are logged and not registered. No OCR in this bounded prototype.
- Strengthened readiness: at least two active offers must have reviewed scope, price, currency and price basis, and every expected field must receive explicit review disposition. Pipeline approval also requires a current brief and an authorized human approver.
- Executed 23 automated tests (4.005 seconds), including 12 new pipeline tests, and 12/12 selected offline exact-match checks. Code and evidence blob hashes were checked against local files before committing. Tests with simulated reviewers and mocked responses are explicitly distinguished from actual human usability and live AI evidence.
- Remaining: Flask interface, real API test, broader semantic/conflict handling, exception disposition workflow, concurrency and web security checks, performance and usability validation, final documentation and license. Student review pending.

## 2026-12-01 — web workbench

- Implemented a server-rendered dashboard using Starlette, Jinja2, Uvicorn and responsive CSS. Flask was not installed and could not be installed in the development environment; the framework change allowed real route tests without changing the document-intelligence architecture.
- Added local account setup, session cookies, CSRF checks, source registration/upload, live/offline extraction controls, explicit per-field review, reviewed comparison, brief downloads, workflow decisions and audit history.
- Ran the complete suite after fixing a multipart file cleanup warning: 28 tests passed in 5.927 seconds. Five new web integration tests exercise login/logout, permission and CSRF denial, three-vendor end-to-end workflow, HTML escaping, live-processing consent, and PDF upload/download. Git blobs of tested files and log matched local hashes.
- Remaining: real API test with student-owned local key, manual browser and stakeholder usability review, additional guardrails, report, presentation, license and final release. The web app is local-only, not production hardened. Student review pending.

## 2026-12-01 — student manual validation and usability refinement

- Student ran 28 tests on Windows (11.556 seconds) and completed the offline workflow through closure. Screenshots, two exported briefs and pasted audit history support the observations in [manual-validation.md](manual-validation.md).
- Student reported that every review jumped to the top. Added fragment redirects and scroll/expanded-section restoration; improved pending/missing labels, revision wording and completed workflow messaging. No database schema migration. New comparison-rule version: comparison-v2; historical briefs unchanged.
- Added three automated regression tests; execution of the updated suite and manual browser verification are pending at this commit. Prior 28-test evidence remains historical. Live AI validation remains pending.

## 2026-12-01 — accordion refinement

- Student confirmed all 31 tests passed on Windows (13.271 seconds) and the browser no longer jumped to the top on review.
- Follow-up feedback: opening Scope should close an already expanded Price field. Added a shared native HTML details group for candidate fields, preserving source panels and scroll restoration. Extended the existing web test to check grouping markup; updated test execution and browser verification pending.

## 2026-12-01 — hybrid input and source quality

- Student confirmed accordion behavior and performed a negative test using random source text. All nine fields were unknown; the old UI treated the artifact as an active vendor offer despite no useful quote facts.
- Added explicit text/PDF/manual modes. Manual capture is a normalized, human-entered source record with nine pending candidates and manual provenance; it does not invoke a model or claim to be an original vendor document. Numeric amount, three-letter currency format, allowed price basis and substantive information checks apply to manual inputs.
- Added narrow deterministic noise screening (punctuation-only or repeated letters), insufficient-information flags and omission from comparison. A coordinator may inspect, correct where supported, or exclude with a required reason. Exclusion preserves original bytes/text and candidate history, invalidates current briefs and reopens review if necessary. The database gains an additive source_exclusions table; historical briefs are unchanged. Rule version comparison-v3.
- Added seven regression tests (38 total expected), pending execution. Accordion behavior confirmed by student; no new automated execution result claimed. Real API validation remains pending.

## 2026-12-01 — bulk human review

- Student requested source-level Approve all, Leave all open and Reject all controls to reduce repetitive clicks, while retaining individual overrides. Added explicit human confirmation, one-source scope, coordinator-only authorization and a single SQLite transaction. Approve all rechecks literal evidence, leaves unsupported/unknown values open, and preserves valid human corrections; it does not establish semantic correctness. Every changed field is audited and a bulk summary records counts. No automatic quote selection, final approval or spending.
- Added four regression tests (42 expected total). Updated execution and browser verification pending; the earlier 31-test run is the last confirmed automated result. The latest hybrid-input changes also await verification.

## 2026-12-01 — final workbench enhancements

- Added progress indicators, request/source/audit filtering, workflow steps, exact-line highlighting, collapsible source sections, status notices and extraction loading feedback. Retained individual/bulk review and accordion behavior.
- Added immutable comparison PDF export (rendered a three-page report from the student's earlier revised JSON using the renderer in a local environment; first page visually inspected, revised price verified in extracted text). The full HTTP route remains to be tested.
- Added approval rationale linked to saved brief, snapshot-specific exception acknowledgments and history, observed diagnostics by execution mode, sanitized API error guidance and additional mocked security cases. Acknowledgment never clears an underlying flag. Additive schema tables preserve legacy data.
- Eight additional tests written (50 total expected). Full updated suite and browser retest pending; latest confirmed suite was 31 tests on Windows. Real API evaluation remains outstanding; mock security tests cannot prove real model prompt-injection resistance.

## 2026-12-01 — final operational finishing touches

- Verified previous GitHub Actions run 46729091196 succeeded on Windows and Linux, with regression and offline evaluation steps passing. This confirms the prior 50-test commit, not the new changes.
- Added persistent responsive sidebar, two additional synthetic scenarios (conflicting prices and untrusted/irrelevant text), read-only system health with API configuration presence and historical live attempt status, and an embedded user guide. No automatic external API probe or provider call is performed.
- Added explicit-consent request-scoped evidence ZIP for coordinator/approver with original artifacts, review state, run records, historical/current saved briefs, PDF reports and related audit history. No account or session tables or environment secrets exported. Original source text and notes are not automatically redacted; inspect before sharing.
- Four additional web tests added (54 expected); new CI and browser validation pending. Feature freeze recommended after this change; prioritize regression, live AI tests and final deliverables.

## 2026-12-01 — review outcome visualization

- Student reported 54/54 Windows tests passed (25.459 seconds); prior CI run 46734775382 passed both OS jobs. Browser screenshots confirmed sidebar, health, guide, and generator scenario review results (23 approved, four unresolved). Student identified a misleading full-green completion bar for five approved and four unresolved fields.
- Replaced the single-color vendor progress bar with proportional approved/corrected (green), unresolved (yellow), rejected (red) and pending (gray) segments, a text legend and accessible description. Kept numerical completion distinct from review outcomes. Added one regression test (55 expected); execution and browser verification pending.

## 2026-12-01 — exception attribution clarity

- Student confirmed 55/55 tests passed on Windows (26.143 seconds) and the segmented bar displayed five approved and four unresolved fields correctly. Student identified that exception cards lacked visible vendor/source attribution.
- Added vendor and quotation labels to source-specific exception cards and acknowledgment history, and a cross-vendor heading with participating reviewed vendor names for comparison differences. Presentation-only change: existing flag IDs, fingerprints, acknowledgments and saved comparison snapshots remain unchanged. Added one web regression test (56 expected); execution and browser verification pending.

## 2026-12-01 — grouped exceptions and navigation polish

- Student requested one heading per affected quotation, no empty groups. Added source-scoped collapsible groups, counts, cross-vendor group, type summary/filter controls, type colors, vendor counters, status colors, candidate filters, visible-group expand/collapse, sticky request links and back-to-top. Sort displayed vendors alphabetically (active source first within vendor), without changing raw comparison order, fingerprints or stored reports. Source links reveal collapsed/filtered panels; candidate accordion remains exclusive. Filters reset after reload. Added two web tests and updated attribution test (58 expected); CI and manual browser checks pending. No schema or dependency changes.

## 2026-12-01 — simplified candidate filter

- Student reported 58/58 local tests passed (27.054 seconds). Removed redundant separate Approved and Corrected filter options; the existing combined Approved / corrected filter matches both statuses. The distinct review actions, badges, source evidence and audit records remain unchanged. Extended the existing workbench regression test; total remains 58, updated execution pending.

## 2026-12-01 — observed live conflict failure and guardrail

- Student confirmed 58 tests passed locally (26.215s). Live AC scenario: three completed gpt-4.1-mini-2025-04-14 runs (10.461, 3.121, 4.102s), 23 approvals, one correction, three unresolved. Evidence ZIP inspected separately. Generator failure archive SR-9a942fea9451: run RUN-487c287bd1ee completed in 4.152447s, nine pending candidates, 17 audit events, no briefs or approved values. Model selected 850 EUR despite 1100 EUR alternative; conflict warning existed but prior backend allowed approval. Preserve original archive unchanged.
- Shared labeled-price conflict rule now withholds candidate price before persistence, audits original grounded proposal, blocks single approval/correction and forces bulk approval to leave price open, including legacy candidates. Current comparison and readiness do not treat conflicting price as supported. UI hides approval/correction controls and explains revision requirement. Rule version comparison-v5. Does not claim general semantic conflict detection. Added two regression tests; 60 expected. CI and actual live retest pending.

## 2026-12-06 — final validation and source review

Student reported 60/60 tests OK after the price safeguard; push CI on 1390afdd succeeded. Live recovery retest intercepted the same 850 EUR proposal, then a clarified 1100 EUR revision was approved. Controlled natural-language benchmark, PDF, prompt-injection sample, invalid input, and intentional authentication failure/retry were exercised. Diagnostics reported 15 live attempts (one intentional failure), 13 offline and two local-validation attempts. Reviewed code for credential handling, role/CSRF boundaries, evidence traceability, state transitions, exports and tests. Found stale active failure warning after successful retry and report readability issues. Updated latest-attempt warning logic, PDF status labels and ordinary field/evidence grouping; retained audit/run history and saved snapshot semantics. comparison-v6; final regression/visual recheck pending. AI-assisted source review is not independent certification. No new business scope.

Final verification: 60 tests OK (30.974 s), 12/12 offline checks, CI success on df8dfdc, recovery warning and 3-page PDF manually verified. Application functionality frozen. Report and synthetic evidence archive prepared as separate submission artifacts.
