# API reference

Base: `/api`; JSON requests except document upload. All user-owned endpoints require the signed session cookie from login or registration.

| Method | Route | Description |
|---|---|---|
| GET | /health | Service mode and storage type |
| GET | /config | Model/settings readiness |
| POST | /auth/register | Create account: name, email, password |
| POST | /auth/login | Login: email, password |
| POST | /auth/logout | Clear session cookie |
| GET | /auth/me | Current user |
| POST | /documents | multipart/form-data, field file |
| GET | /documents | Document metadata |
| GET | /documents/{id} | Metadata and preview |
| DELETE | /documents/{id} | Remove indexed document |
| POST | /workflows | goal, optional document_ids and conversation_id |
| GET | /workflows | Most recent 300 workflows |
| GET | /workflows/{id} | Snapshot + events |
| GET | /workflows/{id}/events | Server-sent JSON snapshots |
| POST | /workflows/{id}/cancel | Request safe-boundary cancellation |
| POST | /workflows/{id}/resume | Resume failed, cancelled or interrupted run |
| GET | /conversations | Recent conversations |
| GET | /conversations/{id} | Messages + metadata |
| GET | /analytics | Recent workflow/outcome statistics |

Workflow initial status: queued. During execution: running. End statuses: completed, partial, failed, cancelled, interrupted. HTTP 202 indicates a queued workflow, not successful completion. HTTP 401 indicates missing/expired auth, 404 indicates missing or inaccessible resource, 409 indicates conflict, 422 indicates validation error, 429 a full queue.

Use FastAPI Swagger at /docs to inspect exact HTTP schemas. Sessions are same-origin cookies.
