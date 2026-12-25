# AgentFlow

AgentFlow is a local-first, goal-driven multi-agent AI workspace. Submit a goal and optional documents, then watch a supervisor coordinate planning, research, execution, and evaluation. The system uses a shared workflow state and can revise an unsatisfactory answer within a bounded loop.

**Stack:** Python · LangChain · LangGraph · Ollama · FastAPI · MongoDB · React. Vite, PyMongo, Pydantic and Pytest are supporting development libraries. No Docker, Redis, Celery, external vector database, or cloud LLM API is required.

## Features

- Five custom agents using one configurable Ollama chat model.
- LangGraph state graph with validated supervisor routing and bounded evaluation/revision.
- RAG: uploaded text-based PDFs or UTF-8 TXT, chunking, local Ollama embeddings, MongoDB document storage, cosine-similarity retrieval.
- Function calling: a deliberately limited, validated `calculate_hours` tool. No shell, arbitrary code execution, web browsing, or external actions.
- FastAPI REST APIs, signed HttpOnly session cookies, scrypt password hashing, owner-scoped queries, origin checks.
- React dashboard, new workflow, agent visualization, execution log, task plan, source excerpts, final result, evaluation, knowledge base, history, follow-up conversations, analytics, settings.
- SSE execution updates with polling fallback, cancel at safe boundaries, resume from the last completed node.
- Persistent conversation messages, workflow metadata, events and application-level checkpoints in MongoDB.
- Explicit demo mode for trying the UI without MongoDB or Ollama. It uses deterministic fixtures in memory; it does **not** perform real AI inference or persist data across restarts.

## Quick start: real AI mode

Prerequisites:
- Python 3.11 or 3.12, Node.js 20+ and npm.
- Ollama installed natively and running.
- MongoDB running locally, or an Atlas connection string (only for database storage).
- Sufficient memory for the selected local models. Check ARM support and model availability for your machine; use a smaller tool-capable model if necessary.

### 1. Prepare Ollama

Run in a terminal:

```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama list
```

If Ollama is not already running as an application/service, start it with `ollama serve`. Do not start a second server if the port is already in use. The default API address is `http://127.0.0.1:11434`. The chat model must support structured output and tool calling. Model quality and speed vary by hardware.

### 2. Backend (Windows PowerShell)

From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated secret into `JWT_SECRET` in `backend/.env`. Set `MONGODB_URI` to your local MongoDB or Atlas URI (with database user permissions and IP access configured). Keep the real file private; it is ignored by Git. Default database name: `agentflow`.

Start the API:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If activation is blocked by PowerShell, use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and run Uvicorn with that Python executable; activation is optional.

### 2. Backend (Linux / WSL / macOS)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
# Set JWT_SECRET and MONGODB_URI in .env.
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run Ollama, MongoDB, and Python in reachable network environments. If using WSL and Ollama is running on Windows, configure the reachable Ollama address in `.env` instead of assuming loopback works. Do not expose Ollama or MongoDB publicly.

### 3. Frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open **http://localhost:5173**. Register a local account. There are no seeded passwords.

The frontend uses the Vite development proxy for `/api` to forward requests to port 8000. Both cookie authentication and SSE use the same browser origin. If the backend address differs, copy `frontend/.env.example` to `frontend/.env` and update `VITE_BACKEND_TARGET`. Keep the browser origin consistent with the backend's `ALLOWED_ORIGINS`.

Swagger API docs: http://127.0.0.1:8000/docs

## Try it without Ollama or MongoDB

Use **explicit demo mode** for a visual walkthrough. Install backend dependencies first, then change `APP_MODE=demo` in the backend environment file (or override with the shell).

PowerShell:

```powershell
$env:APP_MODE="demo"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Linux/macOS:

```bash
APP_MODE=demo python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Start the frontend as above. The interface clearly labels demo mode and fixture results. No live services are contacted in this mode. The same real LangGraph workflow, route validation, bounded revision, tool validation, API and UI are exercised, but model outputs and storage are fixtures. Registration and uploaded documents are deleted from memory on restart.

## Example workflow

1. Register and sign in.
2. Use Knowledge base or New workflow to upload `examples/demo_resume.txt` (fictional data).
3. Select the sample document in New workflow.
4. Submit: *Analyze my resume, identify missing technical skills, and create a 30-day placement preparation roadmap. I can study 3 hours each day.*
5. Watch the execution graph and log. Inspect Task plan, Evidence, Final result and Evaluation.
6. Open the conversation and submit a follow-up. Try cancel or resume on a nonterminal/failed run.

Real mode output depends on your model, provided context and document content. The evaluator's score is an LLM judgment, not guaranteed factual correctness. Use trusted references for important output.

## Structure

```
AgentFlow/
├── backend/
│   ├── app/
│   │   ├── agents/       # Supervisor, planner, researcher, executor, evaluator
│   │   ├── api/          # Routes and Pydantic validation
│   │   ├── core/         # Environment and authentication
│   │   ├── database/     # MongoDB / explicit demo repository
│   │   ├── llm/          # ChatOllama, OllamaEmbeddings, demo fixture
│   │   ├── rag/          # Extraction, chunking, embeddings, retrieval
│   │   ├── tools/        # Tool allowlist and validated calculator
│   │   ├── workflow/     # Shared state, graph and execution/checkpoint manager
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── package.json
│   ├── package-lock.json
│   └── .env.example
├── docs/
├── examples/
├── .github/workflows/ci.yml
├── .gitignore
└── README.md
```

## Architecture

```mermaid
flowchart TD
  UI[React dashboard] <-->|REST and SSE| API[FastAPI]
  API --> JOB[Bounded workflow runner]
  JOB --> SUP[Supervisor node]
  SUP --> P[Planner]
  SUP --> R[Researcher]
  SUP --> E[Executor]
  SUP --> V[Evaluator]
  P --> SUP
  R --> SUP
  E --> SUP
  V --> SUP
  SUP -->|approved or limit reached| END[Final or partial result]
  P & R & E & V & SUP --> LC[LangChain model integration]
  LC --> O[Ollama chat model]
  R --> RAG[LangChain splitter + Ollama embeddings]
  RAG --> M[(MongoDB)]
  E --> T[Allowlisted calculator]
  JOB --> M
  API --> M
```

See [Architecture and failure handling](docs/architecture.md), [API reference](docs/api.md), [interview preparation](docs/interview.md), and [verification notes](docs/verification.md).

## Testing and build

Backend:

```bash
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The tests use the explicit demo provider, with real LangGraph execution and API validation. They cover auth, user isolation, document upload, RAG, tool calling, revision, cancellation, resume, and partial results. A local mock Ollama HTTP endpoint also tests the live adapter’s structured output, embedding and tool-calling contracts; it does not perform real model inference.

Frontend:

```bash
cd frontend
npm ci
npm run build
```

A GitHub Actions workflow runs the backend tests and frontend build.

## Local deployment limitations

This is a portfolio-scale single-process application, not a hardened multi-host service. Use one Uvicorn worker, because the bounded thread pool and cancellation flags are process-local. MongoDB snapshots persist after successful nodes; resume may repeat an interrupted node. Tool calls are side-effect-free. In-flight Ollama requests are not forcibly terminated by cancellation; timeout is checked at safe execution boundaries in addition to the model's request timeout.

The upload and search implementation deliberately uses Python cosine scoring over at most five selected bounded documents, without a vector database or an Atlas Search index. No OCR, live web search or unrestricted file execution. RAG provides excerpts, not guaranteed correctness. Settings are read-only from the UI and configured in `.env`.

Auth is suitable for a local learning project: signed HttpOnly cookies, owner-scoped data and hashed passwords. Before public deployment, add HTTPS, `COOKIE_SECURE=true`, rate limiting, session revocation, email verification, password reset, upload scanning, network restrictions, monitoring and a durable distributed job queue as needed. Review dependency compatibility and security updates. Never commit credentials or private documents.

## Push to GitHub

Extract the archive, open the extracted AgentFlow folder, and run:

```bash
git init
git add .
git commit -m "Initial AgentFlow full-stack implementation"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/AgentFlow.git
git push -u origin main
```

If the target repository already contains commits, clone it first and copy the contents into that working directory instead of overwriting its history. Do not upload `.env`, `.venv`, `node_modules`, `dist`, or personal documents.

## Verification

The source includes executable live-mode adapters and a deterministic test mode. The build and tests verify application behavior in the test environment; running actual Ollama inference and MongoDB requires those external local services or an authorized Atlas connection.
