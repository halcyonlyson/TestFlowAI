# TestFlow AI

**v0.1.0 · Release-ready local MVP.** This build is ready for a portfolio demo on a trusted machine. It is not production-ready. Real-world testing of An’s Pet remains limited, and the live OpenAI API has not been verified.

**A local test management workspace for turning requirements into reviewed test cases, manual results and traceable defects.**

When test cases live in spreadsheets and defects live elsewhere, a passing result can outlast the steps it verified. TestFlow AI saves the exact test case with every run. After an edit, QA can inspect the old result while the dashboard shows which approved cases still need a matching run.

[Quick start](#quick-start) · [Workflow](#testing-workflow) · [Architecture](#architecture) · [Verification](#verification-and-demo-scope) · [Limitations](#limitations-and-v1-direction)

![Project dashboard with coverage, current outcomes and defect breakdowns](docs/screenshots/dashboard.png)

*Chrome capture of the production build. All screenshots use synthetic Sample Store data in a temporary SQLite database. These figures illustrate the reports and do not describe An’s Pet or the automated test suite.*

## Quick start

Tested on Windows with Python 3.13.5, Node.js 22.18.0 and npm 10.9.3. Install dependencies once, then use two PowerShell terminals starting at the repository root. The default demo runs locally without an API key.

**Terminal 1 — FastAPI**

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --reload
```

Startup creates the SQLite tables automatically. Check [API health](http://127.0.0.1:8000/health) or open the [interactive API reference](http://127.0.0.1:8000/docs).

**Terminal 2 — React**

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [TestFlow AI](http://localhost:5173). A fresh database starts empty. On later runs, start Uvicorn from the root and run `npm.cmd run dev` from `frontend/`.

## Testing workflow

```mermaid
flowchart TD
    R[Project requirement] --> M[Write a case manually]
    R --> G[Generate drafts with Mock or OpenAI]
    G --> V{Valid batch?}
    V -->|No| X[Return error and save nothing]
    V -->|Yes| D[Draft]
    M --> D
    D --> Q{QA review}
    Q -->|Reject| J[Rejected]
    J -->|Revise| D
    Q -->|Approve| A[Approved]
    A -->|Edit content| D
    A --> E[Run manually and save snapshot]
    E --> P[Pass]
    E --> B[Blocked]
    E --> F[Fail]
    F --> I[Report a bug]
    I --> T[Investigate and resolve]
    T --> U[QA retests and records a new run]
    U --> C{QA decision}
    C -->|Fix verified| Z[Close]
    C -->|Issue persists| Y[Reopen]
    Y --> T
```

1. **Projects and requirements.** Create a project, select **Open** and add a requirement with an observable acceptance criterion. For a sample exercise, use “Changing the quantity of a 12 USD item from one to three updates the subtotal to 36 USD.”
2. **Test design.** Choose **Generate** on a requirement or **New test case** in Test Cases. Search by title and filter by review status, priority or source.
3. **Review.** Check preconditions, steps, expected outcome and priority. Edit the draft before approval. AI cannot approve cases. Changes to the content or linked requirement return a reviewed case to draft.
4. **Execution.** Run an approved case manually against the target system. Record the observed result as PASS, FAIL or BLOCKED. Each run keeps its own timestamp, notes and snapshot. Runs are append-only.
5. **Defects.** Use **Report bug** on a failed execution. Verify the reproduction steps and set severity and priority. Bugs move from OPEN through IN_PROGRESS and RESOLVED to CLOSED. QA can reopen a resolved or closed bug. A passing retest never closes it automatically.
6. **Reporting.** Inspect gaps in **Traceability**, then download **Matrix CSV** or open **Dashboard** for **Results CSV**. Both exports cover the selected project, regardless of the current search filter.

| Review queue | Approved case and execution history |
| --- | --- |
| [![Test case list with review status, priority and source](docs/screenshots/test-cases.png)](docs/screenshots/test-cases.png) | [![Approved case with steps, expected outcome and linked execution](docs/screenshots/case-detail.png)](docs/screenshots/case-detail.png) |

### Reading the reports

The matrix retains requirements with no cases and those awaiting approval. Follow an ID to inspect its record. Expand history to see earlier runs and linked bugs.

![Traceability matrix linking requirements to cases, executions and bugs](docs/screenshots/traceability.png)

Each approved case contributes at most one current result. The backend selects the newest snapshot matching all current input fields, including the requirement ID and ordered steps. Restoring and approving identical content can make a previous result eligible again.

| Metric | Calculation |
| --- | --- |
| Requirement coverage | Requirements with at least one approved case / all requirements |
| Execution coverage | Approved cases with a matching run / all approved cases |
| Pass rate | PASS / (PASS + FAIL) |
| Blocked rate | BLOCKED / (PASS + FAIL + BLOCKED) |
| Open bugs | OPEN + IN_PROGRESS + REOPENED, including bugs from historical runs |

A zero denominator yields `null` in the API and **N/A** in the UI. CSV exports preserve Vietnamese text with a UTF-8 BOM, quote fields and prefix potential spreadsheet formulas with an apostrophe. The Scope column distinguishes Current, History and Outdated.

## Architecture

```mermaid
flowchart LR
    QA[QA reviewer] --> UI[React and Tailwind CSS]
    UI -->|JSON requests| API[FastAPI routes]
    API --> S[Services and Pydantic validation]
    S --> ORM[SQLAlchemy]
    ORM --> DB[(SQLite)]
    S --> P{Configured AI provider}
    P --> M[Offline Mock]
    P --> O[OpenAI via HTTPX]
    M --> V[Validate complete batch]
    O --> V
    V -->|Valid drafts only| ORM
    API --> R[Project reports]
    R --> ORM
    R -->|Metrics and CSV| UI
```

| Layer | Technologies and responsibilities |
| --- | --- |
| Frontend | React 19, Vite 7, Tailwind CSS 4 and Lucide icons. Shared API client, forms, filters and project navigation. |
| Backend | Python, FastAPI, Uvicorn and Pydantic. Request validation, review rules, execution history and bug transitions. |
| Storage | SQLAlchemy 2 and SQLite with foreign keys. A project owns requirements, each case belongs to a requirement, and bugs link to failed runs. |
| AI and tests | HTTPX for the optional OpenAI integration. Pytest and FastAPI TestClient with isolated SQLite files and mocked provider responses. |

### Repository layout

```text
backend/            API, models, schemas, services, providers and reports
  requirements.txt  Python dependency ranges
  .env.example      Backend settings with empty credential fields
frontend/
  src/              React screens, shared controls, API client and styles
  public/           Application icon
  package-lock.json Locked npm dependency tree
  .env.example      Public API base URL
tests/              API, workflow, provider and reporting tests
docs/screenshots/   Browser captures from the sample project
SPEC.md             MVP scope, acceptance criteria and metric definitions
PROGRESS.md         Milestones, verification results and remaining QA work
AGENTS.md           Repository contribution guidelines
```

## Provider and environment settings

The backend loads `backend/.env` when present. To customize a fresh installation, copy `backend/.env.example` to `backend/.env` and restart Uvicorn. Keep real credentials out of the repository and frontend.

| Variable | Default | Purpose |
| --- | --- | --- |
| `AI_PROVIDER` | `mock` | Select `mock` or `openai` explicitly |
| `AI_TIMEOUT_SECONDS` | `20` | Generation timeout in seconds, greater than zero and at most 60 |
| `OPENAI_MODEL` | Empty | Required for OpenAI. Select a model supporting Chat Completions and JSON mode |
| `OPENAI_API_KEY` | Empty | Supply only through the backend process environment when authorized |
| `DATABASE_PATH` | `testflow.sqlite3` | Relative paths resolve under `backend/` |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Public frontend setting in `frontend/.env.local`. Restart Vite or rebuild after changes |

**Mock provider.** Generates deterministic drafts from templates using the requirement title and description. It works offline after installation. Review the generated assumptions against the actual requirement.

**OpenAI provider.** Set `AI_PROVIDER=openai`, configure `OPENAI_MODEL` and supply `OPENAI_API_KEY` to the backend process. This mode sends requirement text to OpenAI and can incur charges. Only use approved, non-sensitive inputs. To return to offline generation, explicitly switch back to `mock` and restart the backend.

Generation accepts 1–5 cases per request and up to 6,000 characters across the requirement title and description. Pydantic checks the entire batch before a single transaction writes the drafts. Invalid responses, missing configuration and timeouts surface as errors. There is no automatic provider fallback.

## Verification and demo scope

Run these checks from the repository root after installing dependencies.

```powershell
backend/.venv/Scripts/python.exe -m pip check
backend/.venv/Scripts/python.exe -m pytest -q
Set-Location frontend
npm.cmd run build
```

| TestFlow AI check | Observed result |
| --- | --- |
| Pytest regression | **79 passed** across CRUD, draft validation, review, history, bug transitions, project isolation, reporting and CSV safety |
| Python dependency consistency | `pip check` found no broken requirements |
| Production frontend | Vite build succeeded |
| Browser integration | Chrome headless exercised the requirement-to-bug workflow, report navigation and both downloads with isolated demo data |
| OpenAI integration | Mocked HTTP responses only. No paid requests or live model quality assessment |

One Starlette TestClient deprecation warning remains for HTTPX. The automated suite tests TestFlow AI itself.

**An’s Pet** is the designated demo system for manual QA. Real-world validation remains limited. No verified An’s Pet execution results, defects or coverage figures are claimed here. To complete that review, confirm the authorized environment, enter five verified requirements as R01–R05, review the generated cases and run them manually. Record only observed outcomes and compare the matrix and exports with QA notes.

## Limitations and V1 direction

This portfolio MVP is intended for a trusted local machine. It has no authentication or role-based access control. Anyone who can reach the API can read and modify records and download reports. Keep both servers on loopback, avoid sensitive data and review CSV files before sharing. Project selection and CORS do not enforce permissions.

The UI loads project data into memory, and reports are assembled in memory. The application records manual runs and does not execute tests against a target system.

Potential V1 work includes authenticated project access, role-based approvals, paginated reporting, duplicate-case detection and regression impact analysis. These are proposals outside the current release.
