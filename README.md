# YachtService AI

**AI-Assisted Yacht Service Request and Vendor Quote Coordinator**  
CEN 4010 — Principles of Software Engineering | Fall 2026

> Development status: completed academic prototype. Final application commit df8dfdc passed 60/60 regression tests (30.974 s) and 12/12 offline selected-field checks on the student workstation; Windows/Linux CI succeeded. Planned live tests, recovery display and final PDF visual checks completed. See [final validation summary](docs/final-validation.md).

## Problem and purpose

A yacht agency receives service requests, vendor responses, and revised quotes across messages and documents. Staff must compare scope, price, availability, exclusions, and terms without losing track of the original sources. A lower quote may cover less work or use a different price basis.

This project grew from practical experience in yacht charter operations and an informal discussion with a captain about coordinating vendor information. The prototype uses fictional data only. Its goal is to reduce repeated reading and support a transparent human decision, not automatically choose a vendor.

## Solution architecture

The design follows the course's Document Intelligence Agentic AI Pipeline with a small request-state layer.

```mermaid
flowchart LR
    S[Request and quotes] --> I[Intake and source registry]
    I --> D[(Original sources)]
    D --> E[AI candidate extraction]
    E --> F[(Quote facts and request state)]
    F --> X[Exception checks]
    X --> H[Human review workbench]
    D --> H
    H -->|Corrections and decisions| F
    F --> B[Reviewed comparison brief]
    B --> A[Authorized human decision]
```

The model proposes candidate fields, never approved facts. Reviewers inspect the source, approve or correct supported values, and leave unresolved questions visible. Access, policy, audit and version controls apply across the workflow. A changed quote reopens review.

See [requirements and acceptance criteria](docs/requirements.md), [architecture](docs/architecture.md), and [Mermaid source](diagrams/architecture.mmd) for the planned design.

## Bounded demonstration

One fictional AC-maintenance request, three vendors, and a revised quote. The demonstrations include missing availability, different scope and price bases, a duplicate source, reviewer correction, comparison generation, and revision-triggered review. Vendor selection, payments, negotiations, external messaging, and real confidential data are out of scope.

## Stack and execution

Python, Starlette, Uvicorn, Jinja2, SQLite, HTML/CSS, PyMuPDF for text-based PDFs, an OpenAI API adapter, and unittest. Starlette replaces the planned Flask framework; the same domain and pipeline services are retained. A clearly identified offline test mode allows reproducible workflow testing without external credentials; live model extraction was evaluated separately.

### Run the web application locally

Use Python 3.11 (the version tested in CI). In PowerShell on Windows, clone the repository and run:

```powershell
git clone https://github.com/AliOnur70/yacht-service-ai.git
cd yacht-service-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.web --init-user coordinator --username coordinator
.\.venv\Scripts\python.exe -m src.web --init-user approver --username approver
.\.venv\Scripts\python.exe -m src.web
```

Choose separate local passwords (12 or more characters); the commands prompt without echoing. Create each account only once. On macOS/Linux substitute `.venv/bin/python` for the Windows Python executable. Open http://127.0.0.1:8000 and sign in as coordinator. The database persists under `instance/` and is ignored by Git. Stop the server with Ctrl+C. Bind to localhost only; do not expose this development server publicly.

### Demo path

1. Load the synthetic AC-maintenance scenario on the workspace.
2. Extract each of the three sources in offline mode (explicitly not an LLM), or live mode after setting the API key and authorizing external processing for each source.
3. Inspect numbered source lines and review each candidate individually. Approve only supported information; leave unknown values open. Do not approve all fields blindly.
4. Inspect reviewed comparison, missing availability and different scope/price bases. Mark ready for human decision, then save the brief.
5. Register a revised quote before approval using the active source as the revision target; see the old comparison become historical and review the new quote.
6. Sign out and sign in as the approver to record a human workflow decision once a current reviewed brief exists. No external action or vendor selection is performed.
7. Inspect the audit history and download a saved JSON comparison or original PDF.

### Run automated tests and extraction evaluation

Python 3.11 (CI-tested); from the repository root:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.check_extraction
```

The final suite contains 60 tests (31 pipeline, 11 store and 18 web tests). All 60 passed on the student's Windows workstation in 30.974 seconds, and the [latest validated application and license build](https://github.com/AliOnur70/yacht-service-ai/actions/runs/47736281266) passed on Windows and Ubuntu with Python 3.11. No API key is required for the regression suite or offline evaluation. Earlier [web test output](evidence/web-tests.txt), [web validation](docs/web-validation.md), and pipeline logs are historical development evidence, not current test counts. The deterministic offline adapter passed 12/12 exact-match checks on selected fields across two text quotes and one generated text-based PDF. See [test output](evidence/pipeline-tests.txt), [offline extraction output](evidence/offline-extraction.json), and [pipeline validation](docs/pipeline-validation.md).

For a real OpenAI test, securely set `OPENAI_API_KEY` in your local environment and run `python -m src.check_extraction --live`. This sends only the fictional fixtures to the configured OpenAI API and does not approve any candidate values. API usage may incur charges. Live calls were performed on the student's local Windows workstation; see the final validation summary. Mocked adapter tests are not evidence of live model accuracy. Never paste or commit a key. `.env.example` is a reference only; environment variables must be set explicitly.

The local web application is runnable; it is not a production deployment. Previous backend and pipeline validation files are historical snapshots.

## Repository layout

- `src/`: application and domain services
- `tests/`: unit, integration, and scenario tests
- `data/`: synthetic sample inputs
- `docs/`: requirements, architecture, decisions and validation
- `diagrams/`: editable system diagrams
- `evidence/`: actual test and demonstration outputs

## Privacy and responsibility

Use synthetic or explicitly permitted inputs only. Do not commit API keys, real quotes, personal data, or local databases. The AI cannot approve spending, select a vendor, or send commitments. Development assistance, limitations, and validation are recorded in the development log and final validation summary.

Manual Windows workflow evidence and user feedback: [manual validation](docs/manual-validation.md). The current build adds review-context restoration, readable statuses and revised exception wording without changing the database schema. Historical test logs describe the earlier builds; rerun the full suite on the current commit.

### Vendor response input methods

- **Paste quote text:** preserve original text and extract candidates in offline or live mode.
- **Upload PDF:** preserve original text-based PDF bytes and extract candidates.
- **Structured manual entry:** create a clearly identified human-entered capture record (whitespace normalized; currency uppercased). No model call; candidates still require explicit review. Leave unknown fields blank.

A narrow noise heuristic catches punctuation-only and repeated-letter text; it cannot reliably classify arbitrary meaningless prose. If extraction yields no useful quote facts, the source is flagged and omitted from comparison, and readiness is blocked until it is resolved or excluded. A coordinator can exclude any unsuitable active source with a reason before final approval; the audit, source and review history remain. New source exclusions use an additive database table created on startup. Original saved briefs are retained; changed active sources invalidate current briefs. That historical refinement used comparison-v3. See [manual validation](docs/manual-validation.md).

### Bulk human review

After checking a source's evidence, a coordinator may explicitly approve all supported candidates, leave all open, or reject all for that source. Approve all preserves valid existing corrections and leaves unknown/unsupported candidates unresolved. Individual field decisions remain available. Each changed field and the batch summary are audited. Bulk review is not vendor approval or an automated decision.

### Final review workbench refinements

The workspace includes searchable/filterable requests, sources and audit events, workflow steps, per-source review progress, collapsible vendor sections, source-line links, status notifications and an extraction loading indicator. Saved briefs export JSON and paginated PDF; historical snapshots are preserved. New approvals require a human rationale linked to the current brief. Exception acknowledgments bind to the exact comparison evidence snapshot, remain visible, and invalidate any current saved brief; underlying corrections/revisions/exclusions are necessary to remove the corresponding flag. Diagnostics show observed run counts, timings, failures and unsupported values by execution mode, not accuracy or full workflow latency. No external API calls are required for automated tests. These earlier enhancements were subsequently exercised in local browser and regression testing.

### Final operational features

The sidebar links Workspace, AI diagnostics, Audit history (authorized roles only), User guide and System health. Choose AC maintenance, generator repair or electrical maintenance in the synthetic scenario selector. Loading a scenario does not call an AI provider. System health reports SQLite quick_check, versions, supported formats, environment key presence without revealing its value, and the last recorded live extraction outcome. It does not make a connectivity probe. Verify live connectivity through a consented synthetic extraction. In a request's Briefs and workflow status section, coordinators and approvers can explicitly authorize a request-scoped evidence ZIP containing original text/PDF artifacts, review and extraction records, exception/approval records, saved comparisons, PDF reports and relevant audit events. No auth tables or environment configuration are exported; source text and human notes may contain sensitive information, so inspect before sharing. This is not a backup. See the built-in user guide for steps.

Historical CI: https://github.com/AliOnur70/yacht-service-ai/actions/runs/46729091196 (Windows/Linux success, 50 tests and offline evaluation). Final validated CI: https://github.com/AliOnur70/yacht-service-ai/actions/runs/47736281266 (Windows/Linux success, 60 tests and offline evaluation).

The workbench groups source-specific exceptions by quotation (omitting sources with no flags), separates cross-vendor differences, and offers type filters and group controls. Vendor panels include counts and candidate-status filters; status colors have text labels. Alphabetical vendor ordering is a display-only sort, not a ranking, and does not alter comparison snapshots or acknowledgment fingerprints. Sticky request tabs provide a back-to-top link. Filters and panel controls are browser-local and reset on reload; review decisions remain persisted.

### Explicit price conflict safeguard

A live test (Dockside Power, 2026-12-01) proposed 850 EUR despite a second labeled price of 1100 EUR. The new shared deterministic rule withholds the price when multiple distinct labeled amount/currency pairs appear, records the grounded but withheld proposal in audit history, and prevents direct correction/approval and bulk approval from treating that price as established. Other supported fields may still be reviewed. Obtain vendor clarification and register a revision. The rule is intentionally narrow: it detects explicit Price/Total/Rate lines, not all natural-language ambiguity or legitimate itemized alternatives. Prior snapshots are retained; the old pending candidate remains historically visible but cannot be approved. New live runs require a fresh request or revised source. No database migration.

## Final validation and limitations

The submitted Solution Design Report, presentation and validation evidence appendix are provided separately through Canvas. See [final validation summary](docs/final-validation.md) for observed live and offline outcomes, requirements coverage, remaining unverified targets, and AI-assistance disclosure. The final comparison-v6 polish uses the latest attempt for active extraction warnings; all historical failures remain visible in the run history and audit records. PDF status labels are human-readable and ordinary field/evidence pairs are rendered together; very long evidence may flow across pages. No database migration is required.

## License

YachtService AI is licensed under the [MIT License](LICENSE). This license applies to the original project code and documentation; third-party dependencies retain their respective licenses. The application remains an academic prototype, not a production service.
