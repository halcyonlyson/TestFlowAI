# TestFlow AI

**Development branch · V1.2 project membership and audit history.** The original local MVP remains available at tag `v0.1.0`. This version is not production-ready. Real-world testing of An’s Pet remains limited, and the live OpenAI API has not been verified.

**A local test management workspace for turning requirements into reviewed test cases, manual results and traceable defects.**

When test cases live in spreadsheets and defects live elsewhere, a passing result can outlast the steps it verified. TestFlow AI saves the exact test case with every run. After an edit, QA can inspect the old result while the dashboard shows which approved cases still need a matching run.

[Quick start](#quick-start) · [Workflow](#testing-workflow) · [Architecture](#architecture) · [Verification](#verification-and-demo-scope) · [Limitations](#limitations-and-v1-direction)

![Project dashboard with coverage, current outcomes and defect breakdowns](docs/screenshots/dashboard.png)

*The screenshots show the v0.1.0 production build with synthetic Sample Store data. V1.1 adds sign-in and account management. The figures illustrate the reports and do not describe An’s Pet or the automated test suite.*

## Quick start

Tested on Windows with Python 3.13.5, Node.js 22.18.0 and npm 10.9.3. Install dependencies once, then use two PowerShell terminals starting at the repository root. The default demo runs locally without an API key.

**Terminal 1 — FastAPI**

For an upgrade, stop the previous server and back up SQLite first. Keep the existing `DATABASE_PATH`. Startup creates missing account, session, membership and audit tables and adds nullable actor references to cases and executions. Historical records without an actor remain unattributed. Existing V1.1 installations should skip bootstrap and sign in with the current admin account.

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python.exe -m backend.bootstrap
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --reload
```

Run bootstrap only once per database in an interactive terminal. It prompts for the first admin username and a hidden password twice, and refuses to run if any user exists. Usernames are case-insensitive, 3–64 characters, start with a letter or digit and allow ASCII letters, digits, dots, underscores and hyphens. Passwords must be 12–128 characters. Never pass credentials as command arguments. [API health](http://127.0.0.1:8000/health) and the [API reference](http://127.0.0.1:8000/docs) remain public. Business operations require authentication even when called from the API reference.

**Terminal 2 — React**

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [TestFlow AI](http://localhost:5173) and sign in with the bootstrap account. Use the same hostname for UI and API. The default frontend uses the browser hostname on port 8000. Avoid mixing localhost and 127.0.0.1, including in existing `frontend/.env.local` overrides. On later runs, start Uvicorn from the root and run `npm.cmd run dev` from `frontend/`.

## Accounts and access

Administrators use **Accounts** to create users, change roles, reset passwords or disable accounts. An admin cannot disable or demote their own account. Password, role and active status changes revoke the affected user's sessions. Sign out revokes the current session.

| Operation | ADMIN | QA_LEAD | TESTER |
| --- | --- | --- | --- |
| View own session and sign out | Yes | Yes | Yes |
| List, create and update accounts | Yes | No | No |
| Create or delete projects, manage members | Yes | No | No |
| View projects and requirements | All | Assigned | Assigned |
| Edit project details and manage requirements | All | Assigned | No |
| Create, edit or generate cases and record approved runs | All | Assigned | Assigned |
| Approve, reject or delete cases | All | Assigned | No |
| View, create or update bugs, including reopening | All | Assigned | Assigned |
| Close or delete bugs | All | Assigned | No |
| Dashboard, traceability and CSV | All | Assigned | Assigned |
| Audit log | All events | Assigned project business events | No |

### Assigning projects

1. As an admin, create a QA Lead or Tester under **Accounts**. Choose a project in the header, open **Project Members**, select an active account and choose **Add member**. Repeat for other projects. The role is global and cannot be specified by a membership request.
2. Sign in as that user in a separate browser profile. The selector lists only assigned projects. Users without any assignment can still sign out. After a new grant they can choose **Retry**.
3. Choose **Remove** to revoke access. FastAPI rechecks membership on every project request, including downloads, and before saving generated drafts. Removal preserves the account, sessions and historical work. Disabling an account revokes sessions and preserves memberships, so review assignments before reactivation.

| Endpoint | Purpose |
| --- | --- |
| `GET /projects/{key}/members` | List explicit members of one project |
| `POST /projects/{key}/members` | Add a member with a JSON body such as `{"user_id": 4}` |
| `DELETE /projects/{key}/members/{user_id}` | Remove the user from that project |
| `GET /audit-logs` | Filter by `project_id`, `actor_id`, `resource_type`, `resource_id` or `action` |

Open **Audit Log** to filter activity by actor, resource and action. Admins can switch from all activity to one project. QA leads see business activity for the selected assigned project. Account and membership activity stays admin-only. No API edits or deletes audit entries. The log records actor, action, resource, project where applicable, UTC time and limited change metadata. It omits free text, credential values and session data. The initial bootstrap event has no logged-in actor.

New case reviews and executions include the responsible username and ID. Changing case content clears the current reviewer. Earlier audit entries and execution snapshots remain intact. Events and business writes commit together. SQLite administrators can still modify the underlying file, so the log is not tamper-proof.

Missing or revoked sessions return 401. Forbidden operations, missing assignments and failed CSRF or Origin checks return 403. Inaccessible resource IDs may return 404. Previously displayed or downloaded data cannot be recalled.

### Session API

1. Request `GET /auth/csrf` with cookies enabled. Retain the challenge cookie and use the response's `csrf_token` as the `X-CSRF-Token` header on `POST /auth/login` with a JSON username and password.
2. Login issues a new HttpOnly session cookie and returns the public user, absolute expiry in Unix seconds and a session-bound CSRF token. Use `GET /auth/me` to restore this state after reload. Send cookies on every request. All writes require an allowed `Origin` and the current CSRF header. React keeps the CSRF token in memory.
3. Account endpoints are `GET /users`, `POST /users` (username, password, role) and `PATCH /users/{id}` (role, is_active or password). Send `POST /auth/logout` to revoke the current session.

Passwords use Argon2id. SQLite stores a SHA-256 digest of each random 256-bit session token. Tokens are never written to browser storage by JavaScript. Five consecutive attempts per client IP within 60 seconds trigger HTTP 429 on the next attempt. Success clears the counter. This limiter is local to one process.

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
| `APP_ENV` | `local` | Loopback development over HTTP. In `production`, specify HTTPS origins explicitly and serve the API over HTTPS. Cookies use Secure and a __Host- prefix in production |
| `FRONTEND_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated exact origins without trailing slashes. No wildcard. Use a same-site UI and API for SameSite=Strict cookies |
| `SESSION_TTL_SECONDS` | `28800` | Absolute session lifetime in seconds, 1–86400 |
| `VITE_API_BASE_URL` | Browser protocol and hostname on port 8000 | Public frontend setting in `frontend/.env.local`. Restart Vite or rebuild after changes |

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
| Pytest regression | **107 passed** including 79 MVP tests, 19 V1.1 tests and 9 V1.2 tests covering multiple users, project isolation, audit visibility and rollback |
| Python dependency consistency | `pip check` found no broken requirements |
| Production frontend | Vite build succeeded |
| Browser integration | Chrome headless exercised two projects and three separate accounts. Checks covered assignment, scoped selectors, generation, approval, execution attribution, audit filtering and revocation without re-login |
| OpenAI integration | Mocked HTTP responses only. No paid requests or live model quality assessment |

One Starlette TestClient deprecation warning remains for HTTPX. The automated suite tests TestFlow AI itself.

**An’s Pet** is the designated demo system for manual QA. Real-world validation remains limited. No verified An’s Pet execution results, defects or coverage figures are claimed here. To complete that review, confirm the authorized environment, enter five verified requirements as R01–R05, review the generated cases and run them manually. Record only observed outcomes and compare the matrix and exports with QA notes.

## Limitations and V1 direction

This development version is intended for a trusted local machine. Admins have access to every project. Keep local servers on loopback, protect database files and backups, and review CSV files before sharing. Server-side session and membership checks apply independently of the UI.

The UI loads project data into memory, and reports are assembled in memory. The application records manual runs and does not execute tests against a target system.

Planned work includes PostgreSQL migration, automated API testing, duplicate detection and regression impact analysis.
