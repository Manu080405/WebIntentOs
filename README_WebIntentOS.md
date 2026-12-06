# WebIntentOS

**Intent-Based Web Navigation** --- an intent-native web application
that turns a user's goal into a validated, executable workflow.

> SNH --- Build. Break. Innovate.\
> Track: Web Development

## 1. Overview

Traditional websites require users to understand menus, pages, filters
and navigation paths before completing a task. WebIntentOS changes that
interaction model: users describe the outcome they want, and the
platform constructs a workflow of permitted application/API actions.

WebIntentOS is designed to do more than answer questions. It plans
actions, validates them, requests approval, executes them through
backend integrations, verifies/persists results, and exposes an
auditable execution history.

### Example intent

> Investigate Razorpay payment attempts, identify failures, calculate
> success and failure rates, compare dates, and prepare an investigation
> report.

The platform converts the request into a sequence of tool operations and
displays the plan for review before execution.

## 2. Key capabilities

-   **Natural-language intent input** --- users describe a goal instead
    of navigating manually.
-   **Workflow generation** --- converts the intent into structured tool
    steps.
-   **Dependency-aware planning** --- supports ordered steps and data
    dependencies.
-   **Permission and parameter validation** --- checks planned
    operations against the backend tool registry and validation rules.
-   **Human approval** --- the user reviews and approves a workflow
    before execution.
-   **Background execution** --- a separate worker processes queued
    workflows.
-   **Execution monitoring** --- exposes workflow and step status,
    outputs and errors.
-   **Audit history** --- keeps a record of workflow activity.
-   **External integrations** --- Razorpay Test Mode for payment
    investigation and Slack for preparing notifications; sending a Slack
    message is a separate approval-gated action.

## 3. Demonstration workflow

The hackathon MVP demonstrates payment-failure investigation using a
Razorpay **Test Mode** account.

1.  Enter an investigation request in the Intent Workspace.
2.  Review the generated workflow and its steps.
3.  Approve the workflow.
4.  Execute the approved workflow.
5.  Fetch payment attempts for the selected date.
6.  Analyze all attempts to calculate failure rate and summarize failure
    reasons, codes and payment methods.
7.  Compare the selected date with a comparison date.
8.  Generate an investigation report from the actual tool outputs.
9.  Prepare a Slack notification draft. The draft is not sent unless
    separately approved.
10. Inspect the execution details and audit history.

**Safety boundary:** the demonstrated payment investigation is
read-only. It does not initiate refunds, capture payments or modify
payment records. Use Razorpay Test Mode credentials for the demo, never
live credentials.

## 4. Architecture

``` text
┌─────────────────────────────┐
│        React Frontend       │
│ Intent Workspace            │
│ Workflow Approval           │
│ Execution Monitor           │
│ Audit History / Integrations│
└──────────────┬──────────────┘
               │ HTTP API
┌──────────────▼──────────────┐
│        FastAPI Backend      │
│ Intent / Planning Service   │
│ Tool Registry & Validation │
│ DAG / Permission Validation│
│ Workflow & Approval Routes  │
│ Execution / Audit Services │
└──────────────┬──────────────┘
               │ persisted jobs
┌──────────────▼──────────────┐
│       Python Worker         │
│ Executes approved steps    │
│ Persists step results       │
└───────┬──────────────┬──────┘
        │              │
┌───────▼──────┐  ┌────▼──────────┐
│ Razorpay API │  │ Slack Web API │
│  Test Mode   │  │ Approved send │
└──────────────┘  └───────────────┘

       SQLite / SQLAlchemy
   Workflows • Executions • Steps
       Jobs • Audit records
```

The AI planning layer can use the configured Gemini or Groq provider.
API credentials are configured on the backend and must not be exposed in
frontend code.

## 5. Technology stack

  -----------------------------------------------------------------------
  Layer                               Technologies
  ----------------------------------- -----------------------------------
  Frontend                            React (JavaScript / JSX), Vite,
                                      Tailwind CSS, React Router

  Backend                             Python, FastAPI, Pydantic, Uvicorn

  Persistence                         SQLite, SQLAlchemy, Alembic

  HTTP / integrations                 HTTPX, Razorpay API (Test Mode),
                                      Slack Web API

  AI planning providers               Gemini and/or Groq, according to
                                      backend configuration

  Background processing               Separate Python worker using the
                                      persisted job queue
  -----------------------------------------------------------------------

## 6. Project structure

The application is split into two main parts:

``` text
WebIntentOS/
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── models/
│   │   └── ...
│   ├── alembic/
│   ├── tests/
│   ├── worker.py
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── pages/
    │   ├── components/
    │   └── services/
    ├── package.json
    └── ...
```

The exact files may vary by project revision. Use the checked-out
repository as the source of truth.

## 7. Local development setup (Windows PowerShell)

### Prerequisites

-   Python 3.11 recommended
-   Node.js and npm
-   Git (optional, for cloning the repository)

### 7.1 Backend

Open PowerShell:

``` powershell
cd .\backend

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the local environment file if it does not already exist:

``` powershell
Copy-Item .env.example .env
notepad .env
```

Configure the variables required by `backend/.env.example` and the
integrations you intend to use. This includes the relevant AI provider
key, application/authentication settings, and (for the demo) Razorpay
Test Mode and Slack credentials.

**Never commit `.env` or share API keys, bot tokens, or authentication
secrets.**

Apply database migrations if the repository's migration setup requires
them:

``` powershell
alembic upgrade head
```

Start the API in Terminal 1:

``` powershell
uvicorn app.main:app --reload
```

The API is expected at `http://127.0.0.1:8000` in the local development
configuration. API documentation is available at:

``` text
http://127.0.0.1:8000/docs
```

### 7.2 Background worker

Open a second PowerShell terminal:

``` powershell
cd .\backend
.\.venv\Scripts\Activate.ps1
python worker.py
```

Keep the worker running while testing queued workflow executions. The
API and worker must use the same environment configuration and database.

### 7.3 Frontend

Open a third PowerShell terminal:

``` powershell
cd .\frontend
npm install
npm run dev
```

Open the local Vite URL printed in the terminal (commonly
`http://localhost:5173`).

## 8. Environment and integration configuration

Use `backend/.env.example` as the authoritative list of environment
variable names for the checked-out version.

-   **AI provider:** configure the provider key used by the planner
    (Gemini or Groq).
-   **Razorpay:** use a Razorpay **Test Mode** key ID and secret for
    payment investigation. Keep credentials on the backend.
-   **Slack:** configure the bot token on the backend and grant only the
    scopes required by the notification feature. Invite the bot to the
    destination channel.
-   **Frontend/API:** ensure the backend CORS configuration allows the
    local frontend origin.

Do not paste secrets into issue reports, screenshots, source files or
this README.

## 9. Security and safety principles

-   Planned tools are restricted by a backend allowlist.
-   Tool parameters are validated before execution.
-   Workflow steps are checked for valid dependencies.
-   Execution requires user approval.
-   Payment investigation uses read-only API operations.
-   Slack message preparation is separate from sending; sending requires
    explicit approval.
-   Credentials remain in backend environment configuration.
-   Execution results and audit events are persisted for inspection.

This is a hackathon MVP, not a production security certification. Before
public or business-critical deployment, review authentication and
authorization, tenant isolation, HTTPS, secret management, rate
limiting, monitoring, backups, dependency security and recovery
procedures.

## 10. Known demo limitations

-   Razorpay results depend on the records available in the configured
    Test Mode account and the selected date range.
-   A very small number of test payments is useful to demonstrate the
    workflow, but is not statistically representative of real payment
    performance.
-   Empty result sets must be interpreted as "no matching records
    found", not as evidence of a zero failure rate across a broader
    period.
-   The local SQLite-backed worker setup is intended for a
    single-machine MVP and modest development workloads.
-   Provider availability, credentials, permissions and network
    connectivity affect external API steps.

## 11. Suggested live demo script

Use a concise, repeatable sequence:

1.  Open **Intent Workspace**.
2.  Enter:\
    `Investigate Razorpay payment attempts for [date]. Identify failed payments, calculate success and failure rates using all attempts, identify common failure reasons, and generate an investigation report. Do not initiate refunds, capture payments, or modify payment data.`
3.  Show the generated plan and explain the tool validation.
4.  Approve and execute the workflow.
5.  Open **Executions** and inspect the step-by-step outputs.
6.  Highlight the total attempts, failed attempts, failure rate, failure
    code/reason and date comparison.
7.  Show the generated report and the prepared Slack draft.
8.  Open **Audit History** to demonstrate traceability.

For a clean demo, create a small number of intentional test transactions
beforehand and clearly state that all transactions are in Test Mode.

## 12. Team and submission details

-   **Project:** WebIntentOS
-   **Challenge:** WebIntentOS --- Intent-Based Web Navigation
-   **Track:** Web Development
-   **Hackathon:** SNH --- Build. Break. Innovate.
-   **Project ID:** Add the ID assigned by the hackathon registration
    portal.
-   **Team:** Add the registered team member names.
-   **Demo / deployment URL:** Add if publicly deployed.

## 13. Vision

WebIntentOS moves web interaction from **"where do I click?"** to
**"what do I want to accomplish?"**

It provides a controlled bridge between natural-language intent and real
application actions through planning, validation, approval, execution
and auditability.
