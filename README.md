# Nexus — Enterprise AI Operating System

Nexus is a full-stack enterprise AI platform for bringing company knowledge, AI-assisted work, business workflows, and operational insight into one secure workspace.

The project is designed as an AI/ML engineering portfolio application: it demonstrates modern frontend engineering, typed REST APIs, secure identity and access control, retrieval-augmented generation (RAG), AI agents, workflow automation, and deployment practices.

> **Current status:** The local application is fully connected: it includes authenticated workspace routes, role-aware document ingestion, local extraction and vector search, cited RAG chat, AI-agent simulations, operations dashboards, audit logs, and workflow automation. The remaining work is focused on production infrastructure, asynchronous workers, external integrations, and deployment hardening.

## Why Nexus?

Organizations often keep policies, reports, documents, workflows, and AI tools in separate systems. NexusAI aims to provide one role-aware workspace where employees can:

- Find and understand company knowledge.
- Upload and manage enterprise documents.
- Ask grounded questions with cited sources.
- Work with specialized AI agents.
- Monitor tasks, analytics, reports, notifications, and automations.
- Keep AI-assisted operations auditable and permission-aware.

## Product modules

| Module | Purpose | Status |
| --- | --- | --- |
| Workspace UI | Landing page, navigation, dashboard, settings, admin area | Complete |
| Enterprise AI Chat | Ask questions across company knowledge | Complete |
| Knowledge & Documents | Organize and process internal sources with access control | Complete |
| Authentication & RBAC/ABAC | Secure identity, roles, sharing authority, and protected routes | Complete |
| Document Intelligence | Upload, extract, chunk, embed, and index files | Complete |
| Vector Database | Pluggable store abstraction supporting Qdrant & SQLite | Complete |
| RAG | Grounded answers with citations and security pre-filtering | Complete |
| AI Agents | Role-specific assistants and guarded tool calling | Complete |
| Operations Suite | Live Analytics KPIs, Reports synthesis, and Tasks queue | Complete |
| Compliance Audits | Real-time security access auditing and trace logging | Complete |
| Automation Hub | Event triggers, n8n webhooks, S2S API keys, and execution traces | Complete |

## Architecture

```mermaid
flowchart TB
    User["Employee / Manager / Admin"] --> Web["Next.js web application"]
    Web --> API["FastAPI application"]
    API --> DB[("PostgreSQL")]
    API --> Storage["Document storage"]
    API --> RAG["RAG pipeline and vector store"]
    RAG --> Models["LLM provider adapter\nOpenAI / Gemini"]
    API --> Agents["LangGraph agent workflows"]
    Automation["n8n"] --> API
    API --> Audit["Audit logs and observability"]
```

### How the system works locally

1. A user signs in to the Next.js application.
2. FastAPI validates the JWT and checks the user’s role and permissions.
3. When a document is uploaded, the backend validates it, stores it locally, extracts PDF/DOCX/PPTX/XLSX text, creates chunks and embeddings, and records metadata.
4. When a user asks a question, the RAG pipeline retrieves only the documents they are allowed to access.
5. An LLM receives the relevant context and returns an answer with citations, or explicitly states when evidence is insufficient.
6. AI agent and n8n workflow actions are logged for review, approval, and troubleshooting.

## Technology stack

### Frontend

- **Next.js 16** with the App Router
- **React 19** and **TypeScript**
- **Tailwind CSS 4**
- Reusable workspace layout and file-system routes

### Backend

- **Python** and **FastAPI**
- **Pydantic Settings** for environment-based configuration
- **SQLAlchemy** and **Alembic** for relational data and migrations
- **Pytest** and FastAPI’s test client for API verification

### Production platform services still to add

- PostgreSQL for persistent relational data
- Redis and background workers for queued work
- Local vector storage in development, with a path to Qdrant, Pinecone, or Weaviate
- OpenAI and Google Gemini behind an LLM provider abstraction
- LangGraph for multi-step agent workflows
- n8n for external triggers and long-running business automations
- Docker for repeatable development and production deployment

## Repository structure

```text
NEXUS/
├── backend/
│   ├── app/
│   │   ├── api/          # API routers (grows with the product)
│   │   ├── core/         # Configuration, security, logging
│   │   ├── db/           # Database engine, sessions, migrations
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic API contracts
│   │   └── services/     # Business logic
│   ├── tests/            # Backend tests
│   ├── .env.example      # Safe configuration template
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/          # Next.js pages and route layouts
│       └── components/   # Shared interface components
├── docs/                 # Architecture, API, security docs (planned)
└── README.md
```

## Current routes

| Route | Screen |
| --- | --- |
| `/` | Product landing page |
| `/login`, `/register` | Authentication UI previews |
| `/dashboard` | Workspace overview |
| `/chat` | Enterprise chat preview |
| `/knowledge`, `/documents`, `/documents/[id]` | Knowledge and document screens |
| `/agents`, `/agents/[id]` | AI agent screens |
| `/analytics`, `/automation`, `/tasks`, `/reports` | Operations workspace |
| `/settings`, `/admin` | Personal and workspace administration |

## Run locally

### Prerequisites

- Node.js 20+ and npm
- Python 3.11+
- Git

PostgreSQL and Docker are not required for local development: the application uses SQLite by default. They are recommended for production deployment.

### 1. Clone the repository

```bash
git clone https://github.com/PrathamDixit321/NEXUS.git
cd NEXUS
```

### 2. Run the frontend

```powershell
cd frontend
npm install
npm.cmd run dev
```

Open [http://localhost:3000](http://localhost:3000). Select **Explore demo workspace** to navigate the connected interface.

> On Windows PowerShell, use `npm.cmd` if PowerShell blocks `npm.ps1` because of its execution policy.

### 3. Run the backend

Open a second terminal from the repository root:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The API is then available at:

- Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- Readiness check: [http://127.0.0.1:8000/ready](http://127.0.0.1:8000/ready)
- Metrics: [http://127.0.0.1:8000/metrics](http://127.0.0.1:8000/metrics)
- Interactive API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 4. Run the full local stack with Docker

Docker Compose starts PostgreSQL, Redis, the API, a dedicated document-processing worker, and the Next.js app:

```powershell
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000). In this mode, uploads are queued in Redis and processed by the `worker` service. For local non-Docker development, Redis is optional and the API falls back to FastAPI background tasks.

Before a production deployment, copy [`.env.example`](.env.example), set `NEXUS_APP_ENV=production`, and replace the example secret values with unique values of at least 32 characters. The API refuses production mode if development secrets, wildcard CORS, or wildcard trusted hosts are configured.

For Supabase Postgres and Storage setup, follow [the deployment guide](docs/deploy-supabase.md).

## Configuration

The backend reads environment variables from `backend/.env`. Start from `backend/.env.example`:

```env
APP_NAME=Nexus API
APP_VERSION=0.1.0
DEBUG=true
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
DATABASE_URL=sqlite:///./data/nexus.db
UPLOAD_DIR=./data/uploads
MAX_UPLOAD_SIZE_MB=50
```

Never commit `.env`, database credentials, API keys, or JWT secrets. The root `.gitignore` excludes local environment files and dependency folders.

## Testing and quality checks

### Backend

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -q
```

### Frontend

```powershell
cd frontend
npm.cmd run lint
npm.cmd run build
```

`npm.cmd run build` verifies the route tree, TypeScript, and production compilation.

GitHub Actions runs backend tests, frontend lint/build, and Docker Compose validation on every pull request and push to `main`.

The Docker deployment enables request limits for login, document upload, and chat. Development keeps these limits disabled by default; set `RATE_LIMIT_ENABLED=true` to exercise them locally.

## Development roadmap

1. **Production persistence** — PostgreSQL provisioning, migration automation, backups, and retention policies.
2. **Live AI integrations** — managed OpenAI/Gemini credentials, quotas, tracing, and production error handling.
3. **External automation** — deployable n8n workflows, signed webhook verification, and approval notifications.
4. **Production readiness** — CI/CD, observability, security review, load testing, and deployment.

## Security principles

- Secrets are environment variables, never hardcoded or committed.
- Authorization must be enforced by backend queries, not only hidden in the UI.
- CORS defaults to the local frontend origin rather than allowing every website.
- Future document retrieval will be permission-aware and auditable.
- External workflow webhooks will require authenticated requests and validated payloads.

## Contributing

Use focused commits and keep each change scoped to one concern. Examples:

```text
feat: add JWT authentication
feat: implement document upload
feat: add RAG retrieval pipeline
fix: restrict document access by role
docs: document local development workflow
```

## License

This project is currently intended for educational and portfolio use. Add a license before distributing or accepting external contributions.
