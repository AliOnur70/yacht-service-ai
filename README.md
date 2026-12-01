# YachtService AI

**AI-Assisted Yacht Service Request and Vendor Quote Coordinator**  
CEN 4010 — Principles of Software Engineering | Fall 2026

> Development status: backend and document intelligence pipeline implemented; 23 automated tests and 12 selected offline extraction checks passed. The web interface and genuine live API validation remain pending.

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

One fictional AC-maintenance request, three vendors, and a revised quote. The demonstration will include missing availability, different scope and price bases, a duplicate source, reviewer correction, comparison generation, and revision-triggered review. Vendor selection, payments, negotiations, external messaging, and real confidential data are out of scope.

## Planned stack and execution

Python, Flask, SQLite, HTML/CSS/JavaScript, PyMuPDF for text-based PDFs, an OpenAI API adapter, and pytest. A clearly identified offline test mode will allow reproducible workflow testing without external credentials; live model extraction will be evaluated separately.

### Run the current pipeline

Python 3.10+; from the repository root:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.check_extraction
```

The current suite passed 23 tests in 4.005 seconds. The deterministic offline adapter passed 12/12 exact-match checks on selected fields across two text quotes and one generated text-based PDF. See [test output](evidence/pipeline-tests.txt), [offline extraction output](evidence/offline-extraction.json), and [pipeline validation](docs/pipeline-validation.md).

For a real OpenAI test, securely set `OPENAI_API_KEY` in your local environment and run `python -m src.check_extraction --live`. This sends only the fictional fixtures to the configured OpenAI API and does not approve any candidate values. API usage may incur charges. No real API call has yet been performed in the development environment. Mocked adapter tests are not evidence of live model accuracy. Never paste or commit a key. `.env.example` is a reference only; environment variables must be set explicitly.

The project is not yet a runnable web application. The previous backend validation is a historical snapshot.

## Repository layout (in progress)

- `src/`: application and domain services
- `tests/`: unit, integration, and scenario tests
- `data/`: synthetic sample inputs
- `docs/`: requirements, architecture, decisions and validation
- `diagrams/`: editable system diagrams
- `evidence/`: actual test and demonstration outputs

## Privacy and responsibility

Use synthetic or explicitly permitted inputs only. Do not commit API keys, real quotes, personal data, or local databases. The AI cannot approve spending, select a vendor, or send commitments. Development assistance, limitations, and validation will be documented as the project progresses.
