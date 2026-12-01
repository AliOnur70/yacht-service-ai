# Requirements baseline — v1.0 (planned)

Based on Assignment 2, sections 4–5 and 7–8. All requirements remain planned until verified against the running implementation. The IDs are retained for final-report traceability.

## Functional requirements

| ID | Requirement | Acceptance test |
| --- | --- | --- |
| FR-01 | Register a service request with unique ID, yacht/project label, category, source, received date, status and coordinator when known. | Create one request; unknown values remain unknown. |
| FR-02 | Register every original document/message with its own ID, vendor/provider, date, type and revision link. | Two quotes and a revision remain separately retrievable. |
| FR-03 | Extract candidate vendor, scope, price/currency/basis, availability, duration, exclusions and terms from authorized source material. | Compare against independent expected values; omitted data stays unknown. |
| FR-04 | Link each candidate and approved field to a source artifact and usable text/page location where available. | Check every approved field against original evidence; unsupported data is not approved. |
| FR-05 | Normalize offer fields while retaining original wording, price basis and currency. | Fixed total and hourly rates remain distinct; no implied tax/parts coverage. |
| FR-06 | Surface missing required fields, duplicates, conflicts and material scope differences. | Seed and verify each exception separately. |
| FR-07 | Authorized staff approve, correct, reject or leave candidates/exceptions open, preserving original value and review history. | Verify original, corrected value, actor and timestamp after a supported correction. |
| FR-08 | Generate side-by-side brief with reviewed vendor facts, scope, price, availability, exclusions/terms, questions, source references and review status. | Pending values are not represented as approved; unresolved questions remain visible. |
| FR-09 | No autonomous vendor selection, spending approval, negotiation or external commitment. | Adversarial source and forbidden action tests demonstrate blocked or unsupported operations. |
| FR-10 | Maintain status and next action using bounded states and logged transitions. | Exercise allowed and forbidden transitions, verify history. |
| FR-11 | Revisions preserve prior sources, invalidate affected review, and require renewed review before regenerating a current brief. | Change a reviewed quote after readiness, verify stale brief and reopened review. |

## Non-functional requirements

| ID | Target from Assignment 2 | Planned evidence |
| --- | --- | --- |
| NFR-01 | 100% of deliberately unauthorized test inputs rejected or sent to manual handling; no unauthorized external processing. | Authorization, data consent and provider-spy tests. |
| NFR-02 | 100% of unauthorized access attempts in tests blocked and logged. | Authentication/role checks and audit tests. |
| NFR-03 | 100% of approved fields have a source reference and usable location when supported. | Traceability checker across demo brief. |
| NFR-04 | No autonomous approved vendor choice, spending, negotiation or commitment. | Policy/guardrail tests. |
| NFR-05 | All material source, review, state, brief and decision events record actor, time, old/new values; preserve history. | Audit verification, including revision. |
| NFR-06 | For up to three vendor responses totaling at most 20 pages, at least 95% of runs within 30 seconds and none above 60 seconds in the approved test environment. | Repeated timed runs; offline and live separately reported. |
| NFR-07 | At least 4 of 5 reviewers find price, availability, scope differences, open issues and sources within 60 seconds without extra instruction. | Timed human usability test if feasible; otherwise explicitly unverified. |
| NFR-08 | 100% of seeded missing required fields and explicit conflicts surfaced; no fabricated values from unsupported inputs. | Known-answer exception and failure tests. |
| NFR-09 | Each AI run records model/tool, configuration/prompt version and time; only approved configuration used. | Extraction-run record and configuration tests. |
| NFR-10 | Changes to prompts, rules, status or output logic versioned and regression-tested before final demonstration. | Git history, configuration versions and actual regression output. |

These numerical targets are acceptance criteria, not measured results.

## Scope and test scenario

One synthetic AC maintenance service request, three vendors, text and text-based PDF sources, one revised quote, and deliberately seeded missing availability, incompatible scope/price basis, duplicate and conflict examples. No OCR, external messaging, payments, production integrations, real customer information or autonomous commitments.

A source may be registered but fail extraction. Unsupported or uncertain facts remain unapproved. The final demonstration will show both normal and exceptional paths. Human decision-making outside the system is retained; recording that a human made a decision is not an AI approval.
