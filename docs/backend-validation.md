# Backend foundation validation

## Reproduce

Python 3.10+; no third-party dependencies for the current backend slice.

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

Actual development-environment output: [backend-tests.txt](../evidence/backend-tests.txt). Final run: 11 tests passed in 2.474 seconds. This is test-suite duration, not end-to-end AI latency.

## Traceability (partial implementation)

| Requirements | Evidence |
| --- | --- |
| FR-01 | test_request_persists, test_unknown_yacht |
| FR-02, FR-06 | test_source_duplicate_preserved, test_bad_revision_and_missing_review |
| FR-04, FR-07, NFR-03 | test_grounded_correction_keeps_candidate, test_unsupported_candidate_and_unknown_approval |
| FR-09, FR-10, NFR-04 | test_invalid_transition_and_approval_role |
| FR-11 | test_revision_preserves_original_and_reopens |
| NFR-01, NFR-02 | test_unauthorized_source_not_saved, test_viewer_cannot_write, test_logout_revokes_session |
| NFR-05 | test_grounded_correction_keeps_candidate, test_unauthorized_source_not_saved |

## Limitations and next steps

The tests use temporary SQLite databases and synthetic text inputs, with manually supplied candidate fields. This is not proof of model accuracy, PDF parsing, web security, complete audit coverage, or final requirements satisfaction. Source registration currently covers text quotes; PDF byte preservation, exception detection beyond duplicates, versioned AI execution, and the comparison brief remain pending. Literal substring validation cannot prove semantic correctness. Authorization is a shared single-workspace role check plus explicit data authorization, not independent verification of data rights. Concurrent writes, field-level exception dispositions, and stronger readiness/approval conditions require further integration testing. The all-open readiness case is intentionally exercised in the initial tests and should be tightened before final delivery; it does not establish that a decision is appropriate. No live API request or usability study has been performed.

During development, reviewed source evidence and line locations were moved into explicit candidate columns in addition to the audit history, making later comparison generation easier. The same tests were rerun after this change.
