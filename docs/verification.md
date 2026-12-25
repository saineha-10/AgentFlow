# Verification notes

## Verified in the development environment

- Python 3.12: nine backend tests passed.
- Real LangGraph graph executed with deterministic demo fixture provider.
- Login and registration, owner scoping, invalid upload handling, origin checks.
- Document ingestion and cosine retrieval, validated calculator, evaluator rejection/revision, final result, conversation persistence within the demo process.
- Cancellation, checkpoint resume after a simulated exception, partial result when revision limit reached.
- Live ChatOllama adapter tested against a local fake Ollama HTTP endpoint for chat, structured output, embeddings and function calling.
- Node.js 24 / Vite: production frontend build passed.
- Chromium browser smoke test: account registration, dashboard, document upload, workflow execution, SSE/polling integration, result inspection, history and conversations. No uncaught JavaScript errors observed.

## Not verified against actual services

Ollama model inference quality and actual MongoDB connectivity/persistence have not been tested in the development environment because those services/models were not available. Configure your own real services in `backend/.env` and run the example workflow to verify them. Actual speed, model output and ARM compatibility depend on your computer. Demo mode is deliberately labeled and is not a substitute for live testing.

## Suggested live smoke test

1. Ensure the configured chat model and embedding model are downloaded and MongoDB is reachable.
2. Start FastAPI in `APP_MODE=live` and React. Check Settings for model readiness.
3. Register a new user and upload the included fictional resume.
4. Submit the README's example goal. Confirm a real result, evidence and evaluation.
5. Restart FastAPI and check account login, workflow history and conversation data.
6. Stop the Ollama service mid-workflow and verify the failure state. Restart Ollama and resume.
