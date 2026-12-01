# Pipeline validation — development snapshot

## Actual execution evidence

- [Automated test suite](../evidence/pipeline-tests.txt): 23/23 passed in 4.005 seconds (Python development environment, PyMuPDF 1.26.7). Eleven updated regression tests and twelve pipeline tests.
- [Offline extraction check](../evidence/offline-extraction.json): 12/12 selected exact-match checks across three fictional quotes, including one generated text-based PDF. Offline mode is a deterministic label parser, not an LLM.
- Live API adapter: mock response/contract, external consent, invalid evidence, malformed output and provider failure were tested. No actual API call was made. SDK installation and live model accuracy remain unverified in this environment.

## Reproduction

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.check_extraction
```

Set the OpenAI API key securely in your local environment, then run `python -m src.check_extraction --live` for real model evidence. This command sends only fictional fixtures and prints actual candidate checks, per-run timings and flags. It never approves candidates. Exact matching is strict; a semantically correct but differently bounded substring can fail and should be reviewed rather than silently relabeled as a pass.

## Requirement evidence added

| Requirement | Test or check |
| --- | --- |
| FR-02, FR-04 | PDF original bytes and source-line evidence |
| FR-03, NFR-09 | Mock live adapter contract and logged prompt/model; offline known-answer checks |
| FR-05, FR-06 | Three-vendor comparison, fixed/hourly differences, missing availability and explicit labeled price conflicts |
| FR-07, FR-08, NFR-03 | Pending fields excluded; approved fields trace to source lines |
| FR-09, FR-10, NFR-04 | All-open readiness denied; approver role and current brief required |
| FR-11 | Revision invalidates prior brief and reopens review |
| NFR-01, NFR-02 | External processing consent and PDF authorization |
| NFR-05, NFR-10 | Run and brief audit events, prompt/rule versions, regression suite |
| NFR-08 | Unsupported evidence becomes unknown; malformed/provider failure creates no candidates |

## Limitations and design decisions

The extraction schema requires literal single-line values and evidence excerpts; this is intentionally conservative and cannot verify semantic correctness or multi-line facts. PDF input is bounded to 5 MB and 20 pages per document; image-only, blank-page, encrypted or unreadable PDFs are rejected and logged rather than preserved as registered source artifacts. Total pages across all quotes are not yet enforced. Conflict rules detect multiple explicitly labeled prices and differing reviewed wording, not arbitrary semantic conflicts or resolved exception status. Differences are warnings, not vendor rankings. The application is intended for a single local workspace; concurrent requests during extraction and more comprehensive web authorization/CSRF testing remain outstanding. The automatic review calls in tests are synthetic test actions, not genuine stakeholder reviews. The full performance target (including live calls) and five-person usability target have not been validated.

References for the live adapter: [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini).
