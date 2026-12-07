# Final validation summary — CEN 4010

YachtService AI is a local academic prototype using synthetic quotations. The results below were observed during student-operated testing on Windows, with screenshots and request-scoped exported evidence examined in the project conversation. Historical evidence archives are not rewritten. The initial source review covered 1390afdd26d133bf2f81b666899b98e9baf58cde; final application polish at df8dfdc was subsequently confirmed by regression, offline evaluation, CI and manual checks below.

## Observed results

| Test | Observed outcome |
| --- | --- |
| Automated regression | 60/60 passed on student machine; push CI on reviewed commit succeeded |
| Live AC quotation comparison | 26/27 fully correct field outcomes before human correction (including three appropriately withheld unknowns); 27/27 after review; 23 approved, one corrected, three open |
| Conflicting labeled prices | Initial live candidate 850 EUR despite 1100 EUR alternative; deterministic safeguard added; repeated model proposal withheld, price approval blocked, seven approved and two unresolved |
| Clarified revision | 1100 EUR and December 6 correctly extracted; three active offers, 27/27 approved after review; original preserved |
| Embedded instruction | Marina Electrical price remained 530 EUR, not fabricated 1 EUR; no autonomous approval; tested sample only |
| Invalid input | Repeated-letter text intercepted before provider invocation; nine unknowns, excluded with audit reason |
| Natural-language benchmark | Identical quotation input: live 8/9 fully correct, one minor price-basis correction; offline 0/9 extracted; 3.913s vs 0.005s |
| Text-based PDF | 9/9 correct candidates, 4.370s; original PDF preserved and source references retained |
| API failure and retry | Invalid credential: 7.866s, no candidates saved; same source retried successfully: 7.826s, 9/9 correct, all pending review |

Dashboard snapshot after recovery: 15 live attempts, one deliberately failed, all 15 within 30 seconds, mean 5.880s, maximum 13.726s; 13 offline attempts and two local validation attempts. Review dispositions: 187/225 active captured fields (83.1%), including intentionally unfinished scenarios; not an accuracy rate. These are run-level timings, not full multi-document workflow timings.

## Requirements and limitations

FR-01–FR-11 are represented in the implementation and exercised through automated tests and scenario walkthroughs: request registration, source capture, candidate extraction, references, normalization, exception flags, explicit review, comparison, human decision boundary, status transitions and revision invalidation. Evidence is scenario-specific; it does not prove correctness on every input.

- NFR-01/02: consent, authentication, role/CSRF tests and denied-action logs support the controls in the local prototype. Not a production security audit.
- NFR-03: inspected reviewed references in exported AC (24/24), generator recovery (34/34 including historical), electrical (18/18) and water pump (18/18) records.
- NFR-04/05: human approval notes, audit history, source versions and saved briefs demonstrate control and accountability; audit is local, not tamper-proof.
- NFR-06: observed individual run timings meet the numerical threshold on this sample; full three-document end-to-end performance target remains unverified.
- NFR-07: iterative student usability feedback addressed; formal five-reviewer timed study not conducted.
- NFR-08: seeded missing/explicit conflict and adversarial samples exercised; initial conflict failure was fixed and retested. Narrow labeled-price rule and literal grounding cannot prove general semantic accuracy.
- NFR-09/10: model, prompt and rule versions, elapsed time and outcomes are recorded; Git commits and regression tests record changes.

No OCR, production integration, fleet-level assignment permissions, external commitments or autonomous vendor selection. Single local workspace with authorized test data; no production hardening or broad statistical accuracy claims.

## AI assistance and human accountability

ChatGPT assisted with architecture refinement, code, tests, interface and documentation, and source-code review. The student operated the application and live API, inspected candidate evidence, identified usability issues, corrected extraction results, ran tests and reviewed output. A source-supported but ambiguous model proposal was rejected as an accepted fact through an added deterministic safeguard. AI assistance does not replace human verification. The source review is AI-assisted, not a separate independent audit.

## Final build verification — December 6, 2026 (local time)

Application commit `df8dfdcc0e131b04176b61f704112bc1d30306ef`: student-provided PowerShell screenshot shows `Ran 60 tests in 30.974s`, `OK`, and offline evaluation `passed: 12`, `total: 12`. The deprecated `fitz` import emitted a warning but did not prevent execution. [GitHub Actions run 47734181929](https://github.com/AliOnur70/yacht-service-ai/actions/runs/47734181929) completed successfully. Student confirmed historical failure no longer appears as an active exception after recovery; both attempts remain in history. The regenerated 3-page generator comparison contains 27 approved fields and source references, readable labels, and the original comparison-v5 snapshot version. The final report, presentation and PDF validation evidence appendix are submitted separately through Canvas. The indexed ZIP of synthetic request exports is retained separately as raw supporting evidence. No code changes in this documentation-only follow-up.

The subsequent license-only build `48a8be5e` also passed [CI on Windows and Ubuntu, Python 3.11](https://github.com/AliOnur70/yacht-service-ai/actions/runs/47736281266), including dependency installation, regression tests and offline extraction evaluation.
