# TestFlow AI

**v1.0.0 · Local QA portfolio** | [215/215 tests](#verification-and-demo-scope) | [GitHub Actions SUCCESS · 0982454](https://github.com/halcyonlyson/TestFlowAI/actions/runs/53011516449) | [Original MVP](https://github.com/halcyonlyson/TestFlowAI/tree/v0.1.0)

**Manage requirements, review AI-assisted drafts, run manual and API tests, and trace defects back to the version tested.**

When test cases live in spreadsheets and defects live elsewhere, a passing result can outlast the steps it verified. TestFlow AI saves the exact test case with every run. After an edit, QA can inspect the old result while the dashboard shows which approved cases still need a matching run.

[Quick start](#quick-start) · [Workflow](#testing-workflow) · [Architecture](#architecture) · [Verification](#verification-and-demo-scope) · [Limitations](#limitations)

![Project dashboard with coverage, current outcomes and defect breakdowns](docs/screenshots/dashboard.png)

*V1 production build with synthetic Sample Store records in temporary SQLite. Five of six requirements have approved cases. Four cases have runs, including one blocked run. The pass rate counts only the two passes and one failure. These figures describe neither An’s Pet nor the automated suite.*

## Quick start

Tested on Windows with Python 3.13.5, Node.js 22.18.0 and npm 10.9.3. Install dependencies once, then use two PowerShell terminals starting at the repository root. The default demo runs locally without an API key. For a fresh checkout, leave DATABASE_URL unset for SQLite and use AI_PROVIDER=mock. See [configuration](#provider-and-environment-settings) for overrides. For PostgreSQL, complete the schema setup below before bootstrap.

**Terminal 1 — FastAPI**

For a SQLite upgrade, stop the previous server and back up SQLite first. Keep the existing `DATABASE_PATH`. Startup creates missing account, session, membership and audit tables and adds nullable actor references to cases and executions. Historical records without an actor remain unattributed. Existing V1.1 installations should skip bootstrap and sign in with the current admin account.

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

## PostgreSQL and offline migration (V1.3)

Run from the repository root with the backend virtual environment activated and requirements installed. Keep connection strings in the ignored `backend/.env` or a private process environment. Use the `postgresql+psycopg` scheme with URL-encoded credentials, host, port and database name. Never pass passwords on the command line. Leave DATABASE_URL blank to retain SQLite.

**Fresh PostgreSQL installation or upgrade.** Provision a private PostgreSQL 18 database. Stop writers and back up any existing database. With a schema owner connection in DATABASE_URL, run `python -m alembic upgrade head` and `python -m alembic check` from the root (V1 head `v16`). Switch to a dedicated application role before bootstrap or startup. Grant application table access, sequence usage, read access to alembic_version and only SELECT/INSERT on audit_logs. Verify health, sign-in and project access before resuming writes.

For a failed PostgreSQL upgrade, keep writes disabled. Restore the pre-upgrade backup to a separate database, verify the revision, row counts, sequences and access with the matching application version, then change the private connection setting. This recovery procedure still needs a live rehearsal.

For rehearsal in an isolated environment, set TEST_DATABASE_URL in the test process environment to a dedicated local `testflow_v13_test` database with permission to create schemas. Run `python -m pytest -q`. Tests create and remove their own random schemas. To include the legacy snapshot check, set TF_LEGACY_COPY to an offline copy of the SQLite file. Tests use Mock AI. No existing PostgreSQL application database is required.

After explicit cutover approval, stop all writers and checkpoint SQLite. Use an empty, dedicated PostgreSQL database owned by the migration role. Set DATABASE_URL in the migration process only. Store backups in a private directory outside Git. Each backup path must be new. Backups contain sensitive account and session records.

```powershell
python -m alembic upgrade head
python -m alembic check
python -m backend.migrate PATH_TO_OFFLINE_COPY PRIVATE_BACKUP_1.sqlite3
python -m backend.migrate PATH_TO_OFFLINE_COPY PRIVATE_BACKUP_2.sqlite3 --apply
```

The first transfer rolls back after checking all rows and sequences. Review counts before applying. Both runs use a fresh backup and a disposable copy for legacy schema changes. The tool rejects populated targets and transfers whole tables in memory. Sessions stay behind. Sign in again, or bootstrap once if the old database had no accounts. Verify reports and history before enabling writes and persisting DATABASE_URL for the server. PostgreSQL startup requires the current Alembic revision.

On failure, keep the server stopped and inspect the target. Failed transactions roll back. Before accepting new writes, revert by clearing DATABASE_URL and pointing DATABASE_PATH at the untouched SQLite source or a verified restored copy. After new writes, reconcile changes first. Alembic downgrade to base drops tables and is for disposable tests only.

## Accounts and access (RBAC matrix)

Administrators use **Accounts** to create users, change roles, reset passwords or disable accounts. An admin cannot disable or demote their own account. Password, role and active status changes revoke the affected user's sessions. Sign out revokes the current session.

| Operation | ADMIN | QA_LEAD | TESTER |
| --- | --- | --- | --- |
| View own session and sign out | Yes | Yes | Yes |
| List, create and update accounts | Yes | No | No |
| Create or delete projects, manage members | Yes | No | No |
| View projects and requirements | All | Assigned | Assigned |
| Edit project details and manage requirements | All | Assigned | No |
| Create, edit or generate cases and record approved runs | All | Assigned | Assigned |
| Configure authorized API targets | All | No | No |
| Run approved API tests, inspect duplicates and view regression plans | All | Assigned | Assigned |
| Decide duplicates, request optional AI assessment and review regression proposals | All | Assigned | No |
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

New case reviews and executions include the responsible username and ID. Changing case content clears the current reviewer. Earlier audit entries and execution snapshots remain intact. Events and business writes commit together. Database administrators can still modify the underlying file, so the log is not tamper-proof.

Missing or revoked sessions return 401. Forbidden operations, missing assignments and failed CSRF or Origin checks return 403. Inaccessible resource IDs may return 404. Previously displayed or downloaded data cannot be recalled.

### Session API

1. Request `GET /auth/csrf` with cookies enabled. Retain the challenge cookie and use the response's `csrf_token` as the `X-CSRF-Token` header on `POST /auth/login` with a JSON username and password.
2. Login issues a new HttpOnly session cookie and returns the public user, absolute expiry in Unix seconds and a session-bound CSRF token. Use `GET /auth/me` to restore this state after reload. Send cookies on every request. All writes require an allowed `Origin` and the current CSRF header. React keeps the CSRF token in memory.
3. Account endpoints are `GET /users`, `POST /users` (username, password, role) and `PATCH /users/{id}` (role, is_active or password). Send `POST /auth/logout` to revoke the current session.

Passwords use Argon2id. The database stores a SHA-256 digest of each random 256-bit session token. Tokens are never written to browser storage by JavaScript. Five consecutive attempts per client IP within 60 seconds trigger HTTP 429 on the next attempt. Success clears the counter. This limiter is local to one process.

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
    D --> L[Compare potential duplicates]
    L --> Q
    R --> H[Revise requirement and inspect impact]
    H --> N[Confirm or exclude proposed retests]
    N -->|Confirmed and approved| A
    Q -->|Reject| J[Rejected]
    J -->|Revise| D
    Q -->|Approve| A[Approved]
    A -->|Edit content| D
    A --> E[Run manually and save snapshot]
    A --> API[Run approved API configuration]
    E --> P[Pass]
    API -->|Assertions pass| P
    API -->|Assertions fail| F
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

### Automated API tests (V1.4)

Use Python 3.11+ and run `python -m alembic upgrade head` with the schema owner in a private migration environment before starting the backend. Revision `v14` adds nullable JSON columns to projects, cases and executions and an execution index. Existing manual runs stay intact. Restart the server with the restricted application role. Downgrading removes API configurations and result metadata.

1. As Admin open project details and save the authorized endpoints, one exact `host/path` per line. Use public HTTPS on port 443. Leave this list empty until the system owner has approved testing. No arbitrary URL, port, IP literal, fragment or query belongs in this list.
2. Open a case and choose a target and GET, POST, PUT, PATCH or DELETE. Enter headers and query strings as JSON objects with string values. Only Accept, Accept-Language, Content-Type (application/json) and X-Test-Id are allowed. Use a JSON body for non-GET calls only. Configure 1–20 assertions, then save. Changes clear the reviewer and return the case to DRAFT.
3. An Admin or assigned QA lead reviews the saved configuration and approves the case. An assigned tester, QA lead or Admin can use **Run Test**. Confirm each non-GET request after checking the endpoint and payload. An interrupted write may have reached the target even if no response was recorded. Check the target before retrying.
4. Open execution history to inspect the method, configuration revision, HTTP status, elapsed milliseconds and individual outcomes. Status checks compare integers, timing uses an inclusive millisecond limit, JSON checks parse UTF-8, field equality compares a typed scalar at a dotted path such as `items.0.id`, and contains searches case-sensitive text. Include a status assertion when HTTP errors must fail. All checks passing gives PASS, any failed check gives FAIL. Timeouts, transport failures, redirects, non-identity encoding and size violations during execution give BLOCKED. Manual entry remains available.

The authenticated endpoints are GET/PUT `/projects/{id}/api-targets`, GET/PUT `/test-cases/{id}/api-config` and POST `/test-cases/{id}/api-run`. Supply the saved revision and explicit `confirm_write` for non-GET calls. History uses the existing executions API. Membership is resolved from the case's requirement. API changes and runs use the existing project, case and execution audit records.

Only public fixtures are supported. Configuration is persisted and visible to project members. Never enter keys, cookies, passwords or sensitive values. Input checks reject credential headers and common secret patterns but cannot identify every unlabeled value. The runner stores no raw responses or request data in execution reports. It pins a validated public IP, preserves the hostname for TLS and Host, ignores proxy environment settings, and follows no redirects. Limits are 32 KiB incoming JSON, 16 KiB configuration and outgoing request budget, 64 KiB response body, 5 seconds per call and 10 recorded API runs per account per minute. The authorization write lock is held during the call, so concurrent writes may wait.

### Duplicate detection (V1.5)

Open a test case to compare it with the 100 most recent other cases in the same authorized project. The editor warns after create, edit or generation. Saving succeeds even when the warning check is unavailable. Choose a threshold (default 75%) and select **Scan**. Select one of the top 10 matches to inspect both cases. Check differing objectives and expected outcomes before acting.

- **Exact** compares all five fields after Unicode NFKC normalization, case folding and whitespace normalization. Step order and boundaries matter. Punctuation and Vietnamese accents are retained.
- **TF-IDF / cosine** compares word and punctuation tokens and adjacent token pairs. Each field uses the first 512 tokens per case and smoothed IDF over the two cases. Weights are title 30%, description 10%, preconditions 5%, steps 25% and expected result 30%. Fields empty on both sides are excluded. The score measures wording overlap, not a probability. Similar phrasing can hide opposite goals. Different wording or the candidate limit may hide genuine duplicates.
- **OpenAI assessment** is optional and separate. The default mock setting performs lexical checks offline with no key. Only an Admin or assigned QA lead can request assessment of a selected pair, after explicit confirmation that all five fields of both cases are public and authorized for sharing. The existing OpenAI provider must be configured. The request may incur charges. A 6,000-character JSON limit and a sensitive-data filter apply. Filtering cannot guarantee privacy. Never submit private data. The model returns an advisory verdict and reason without changing scores or review decisions.

**Mark as Duplicate** and **Dismiss** are available to Admins and assigned QA leads. Decisions apply in either direction. They are stored as immutable test-case audit events with IDs, revision, score and method. The latest decision for the current pair is effective. Editing either case expires prior decisions, even if the text is later restored. A dismissed pair stays visible for review. No case is automatically modified, merged or deleted.

For the API, use GET `/test-cases/{id}/duplicates?threshold=0.75` (range 0–1, optional `summary=true` for a warning only). Append `/{other}/review` to the base duplicates path for POST with revision, decision (`duplicate` or `dismiss`) and previous_id when replacing a decision. POST `/{other}/semantic` requires revision and explicit share_public_data consent. Rescan after a conflict. Revision `v15` adds a content revision to cases and an index to audit logs.

### Requirement revisions and regression plans (V1.6)

Run `python -m alembic upgrade head` with the schema owner before starting v16. The local runtime is already at v16. It assigns legacy executions to requirement revision 1 and gives each case a stable plan identity. Pre-upgrade requirements use their current text as a baseline. The original actor and timestamp are unknown. New requirements record the creator and UTC timestamp. Saving identical title and description adds no revision.

Open a requirement and choose a revision to compare before and after. Open project details for the full regression plan, or a requirement or case for its proposals. Filter by risk, review status or regression status. Follow the linked case and latest execution to inspect existing evidence.

- **Direct impact** includes every linked case. HIGH priority gives HIGH risk. Other priorities give MEDIUM. Direct links are never filtered by text similarity.
- **Potential impact** compares added and removed words in context with the five case fields, using offline TF-IDF/cosine. The search considers up to 100 recent cases under other requirements in this project and suggests the best 10 scoring at least 0.18. Scores of 0.65 or more with HIGH case priority give HIGH risk. Other scores from 0.35 give MEDIUM, the rest LOW. This heuristic estimates wording overlap. A shared term may be incidental, and paraphrases may be missed.
- **Review** is manual. An Admin or assigned QA lead may confirm or exclude pending proposals. All authorized members can view the plan. A new proposal for the same requirement and case supersedes the previous one. Other outstanding suggestions retain their originating revision. Review decisions are audited and never change the case approval or run tests. After confirmation, use the existing manual or approved API execution flow. A current PASS or FAIL completes the retest. BLOCKED still needs attention.
- **Optional semantic assessment** uses the configured OpenAI provider for one pending proposal after explicit consent to share its public before/after text and case fields. The 6,000-character limit, sensitive-data checks and permission recheck apply. Assessments are advisory and cannot confirm or exclude a proposal. Mock mode stays offline.

GET `/requirements/{id}/revisions` returns history. GET `/projects/{id}/regression-plan` returns active proposals. POST `/requirements/{id}/regression/{case_id}/review` accepts proposal_id and decision (CONFIRMED or EXCLUDED). POST to the sibling `/semantic` endpoint requires proposal_id and share_public_data set to true. Reload after a conflict.

### Reading the reports

The matrix retains requirements with no cases and those awaiting approval. Follow an ID to inspect its record. Expand history to see earlier runs and linked bugs.

![Traceability matrix linking requirements to cases, executions and bugs](docs/screenshots/traceability.png)

Each approved case contributes at most one current result. The backend selects the newest snapshot matching all current input fields, including the requirement ID and ordered steps. The requirement revision must also match. A direct change makes earlier executions stale, even if the requirement text is later restored or the proposal is excluded. Confirming potential impact invalidates runs recorded through that decision. Pending or excluded potential impact alone leaves previous results eligible.

Dashboard counts stale executions separately from distinct cases needing review or retest. Traceability retains old snapshots, revision numbers and linked bugs. CSV marks old requirement results as Stale. Existing coverage rules still require approved cases.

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
    UI -->|Session cookie and CSRF on writes| API[FastAPI authentication and project RBAC]
    API --> S[Services and Pydantic validation]
    S --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL 18)]
    AL[Alembic migrations] -->|Schema v16| DB
    ORM --> SQ[(SQLite)]
    S --> RUN[HTTPX runner for approved HTTPS targets]
    S --> REV[Duplicate review and regression planning]
    REV --> ORM
    S --> AUD[Audit events]
    AUD --> ORM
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
| Storage | SQLAlchemy 2 with PostgreSQL or SQLite with foreign keys. A project owns requirements, each case belongs to a requirement, and bugs link to failed runs. |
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
SPEC.md             V1 scope, acceptance criteria and metric definitions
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
| `DATABASE_URL` | empty | PostgreSQL via Psycopg 3. Overrides DATABASE_PATH when set. |
| `TEST_DATABASE_URL` | empty | Dedicated local testflow_v13_test only. Enables PostgreSQL tests. |
| `DATABASE_PATH` | `testflow.sqlite3` | Relative paths resolve under `backend/` |
| `APP_ENV` | `local` | Loopback development over HTTP. In `production`, specify HTTPS origins explicitly and serve the API over HTTPS. Cookies use Secure and a __Host- prefix in production |
| `FRONTEND_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated exact origins without trailing slashes. No wildcard. Use a same-site UI and API for SameSite=Strict cookies |
| `SESSION_TTL_SECONDS` | `28800` | Absolute session lifetime in seconds, 1–86400 |
| `VITE_API_BASE_URL` | Browser protocol and hostname on port 8000 | Public frontend setting in `frontend/.env.local`. Restart Vite or rebuild after changes |

**Mock provider.** Generates deterministic drafts from templates using the requirement title and description. It works offline after installation. Review the generated assumptions against the actual requirement.

**OpenAI provider.** Set `AI_PROVIDER=openai`, configure `OPENAI_MODEL` and supply `OPENAI_API_KEY` to the backend process. This mode sends requirement text to OpenAI and can incur charges. Only use approved, non-sensitive inputs. To return to offline generation, explicitly switch back to `mock` and restart the backend.

Generation accepts 1–5 cases per request and up to 6,000 characters across the requirement title and description. Pydantic checks the entire batch before a single transaction writes the drafts. Invalid responses, missing configuration and timeouts surface as errors. There is no automatic provider fallback.

## Continuous integration

[TestFlow CI](https://github.com/halcyonlyson/TestFlowAI/actions/workflows/ci.yml) runs on pushes and pull requests targeting `main` and `develop/v1`. The workflow uses read-only repository access, Python 3.13, Node 22 and a disposable PostgreSQL 18 service. It checks private-file patterns, installs dependencies, runs Alembic upgrade and schema comparison, runs the full SQLite and PostgreSQL suite with Mock AI, builds the frontend and runs pip-audit and npm audit. Any skipped test fails the job. No runtime database, paid AI call, deployment or uploaded test artifact is required. [Baseline run 53011516449](https://github.com/halcyonlyson/TestFlowAI/actions/runs/53011516449) completed successfully on develop/v1 at 0982454. Check the workflow history for subsequent branch runs.

For a full local run, configure the dedicated `TEST_DATABASE_URL` described above, leave `AI_PROVIDER=mock` and run the checks below. Without a dedicated test URL only the SQLite subset is available. An isolated pre-auth SQLite fixture is generated when TF_LEGACY_COPY is unset. PostgreSQL integration tests use random schemas inside the local test database. Never set the test connection to an application database. To repeat dependency checks, freeze a fresh backend installation to a temporary file before installing pip-audit. Run `python -m pip_audit --disable-pip --no-deps -r PATH_TO_FREEZE` and `npm audit --audit-level=moderate` in the appropriate environments.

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
| Pytest regression | **215/215 passed, 0 skipped** on Windows with Python 3.13, PostgreSQL 18 and SQLite. Includes 208 baseline and 7 additional integration checks |
| Python dependency consistency | `pip check` found no broken requirements |
| Production frontend | Vite build succeeded |
| V1.7 clean install | pip check passed, 36 resolved Python packages audited and npm audit reported no known vulnerabilities at check time. The production build succeeded after npm ci. |
| V1.7 integration | Generated draft through defect closure and regression retest, project isolation for 12 new endpoint paths, DNS recheck, redaction, SQLite backup/restore, empty PostgreSQL and a populated v13 upgrade to v16. |
| V1.7 browser | Local headless Chrome checked the regression workflow and page width at 1440, 768 and 390 pixels using disposable accounts and data. |
| V1.6 migration | v16 preserved five requirements, five cases and one execution on testflow_ai_db. Health returned 200. Anonymous plan access returned 401. |
| Regression UI | Chrome headless with isolated fixtures verified revision comparison, plan filtering, confirmation, exclusion, execution link, stale and pending indicators. |
| V1.5 migration | Alembic head v15 on testflow_ai_db. Five cases and one audit entry preserved. Health HTTP 200, unauthenticated scan HTTP 401. |
| Duplicate review | Chrome headless on isolated SQLite verified the comparison, threshold, mark, dismiss, expiry and warnings after editing and mock generation. OpenAI responses were mocked. |
| V1.4 migration | Alembic upgraded testflow_ai_db to v14. Existing project, case and execution rows matched. Health returned HTTP 200. |
| API test editor | Chrome headless with temporary SQLite and mocked HTTPX verified endpoint setup, save, review, run, assertion details, history and cancelling PATCH. A separate loopback server tested HTTP transport. |
| Browser integration | Chrome headless exercised two projects and three separate accounts. Checks covered assignment, scoped selectors, generation, approval, execution attribution, audit filtering and revocation without re-login |
| OpenAI integration | Mocked HTTP responses only. No paid requests or live model quality assessment |

Starlette warns about HTTPX in TestClient. The local release run also warned that Pytest could not write its cache. The automated suite tests TestFlow AI itself.

**An’s Pet** is the designated demo system for manual QA. Real-world validation remains limited. No verified An’s Pet execution results, defects or coverage figures are claimed here. To complete that review, confirm the authorized environment, enter five verified requirements as R01–R05, review the generated cases and run them manually. Record only observed outcomes and compare the matrix and exports with QA notes.

## Limitations

The production cookie configuration was exercised with TestClient over simulated HTTPS, including Secure, HttpOnly, SameSite and the host prefix. Live TLS termination, reverse proxy trust, cross-worker login throttling and operational disaster recovery remain unverified. The API runner only allows approved public HTTPS endpoints. A test-only HTTPX transport maps one named fixture to an independent loopback server. There is no localhost exception in production. Input filtering and pattern scans cannot guarantee detection of every secret.

Before production use, test restore of protected PostgreSQL backups on a separate server, verify data and sequence values, and establish recovery targets. SQLite transfer and rollback tests do not cover PostgreSQL point-in-time recovery. The retained pre-cutover SQLite file does not include subsequent PostgreSQL writes.

This local portfolio release requires a trusted machine and is not production-ready. Admins have access to every project. Keep local servers on loopback, protect database files and backups, and review CSV files before sharing. Server-side session and membership checks apply independently of the UI.

The UI loads project data into memory, and reports are assembled in memory. API execution requires a reviewed case and an authorized target. Browser automation of external systems is outside scope.

Requirement history and plan items are stored as JSON per requirement. This is intended for small projects. Review project access and archive policy before scaling.
