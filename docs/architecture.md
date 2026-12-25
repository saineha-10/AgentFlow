# Architecture and failure handling

## Workflow state

Each run saves the original goal, selected document IDs, recent conversation context, plan, retrieved evidence, research, tool calls, draft, evaluation, revision count, routing reason and phase. The supervisor routes to the next allowed stage. Every node returns only its updates; LangGraph carries the state.

1. Planner produces a validated ordered task list.
2. Researcher uses the goal and plan as a retrieval query. It embeds the query with Ollama and compares it to stored chunk vectors. Selected excerpts and their page/source metadata are included in a research prompt.
3. Executor receives plan, research, recent conversation, previous draft and feedback. ChatOllama may request `calculate_hours`; Python validates and invokes it, returns the tool result, then collects the text output.
4. Evaluator returns approved/score/feedback. Application requires approved and score >= 75; otherwise it increments the revision counter, routes to executor and repeats, or finishes with a partial result.
5. Supervisor returns to the finish route after the evaluator concludes.

The supervisor can propose a route, but deterministic dependencies validate it and enforce a safe fallback. The user cannot grant arbitrary tool privileges by prompt. Only an allowlisted calculator is executable.

## Persistence

MongoDB collections:
- users: unique normalized email, scrypt password hash.
- workflows: owner, goal, conversation, selected docs, mode, status, node states, timing, state snapshot.
- events: node start/completion, review, queue, failure, cancellation.
- documents: filename, text chunks, page numbers, vectors and embedding model metadata.
- conversations: owner, title, timestamps.
- messages: conversation, workflow, role, content.

MongoDB IDs are random strings. Each real-mode upload saves extracted chunks and embeddings (not raw PDF bytes). Deleting a document does not erase copies of previously retrieved excerpts from workflow history. Application-level state snapshots are not the LangGraph checkpointer API; completed nodes persist full state and resume rebuilds the graph starting with the supervisor. No tool with irreversible side effects is provided.

## Execution and recovery

FastAPI creates the record and queues the job in a bounded ThreadPoolExecutor; returns an ID immediately. It queries persistent snapshot and event records through REST and SSE. React listens to SSE, with polling fallback. A refresh can fetch existing state without restarting the run.

- Invalid routing: supervisor's model answer is checked against the deterministic allowed route.
- Invalid structured output: one regeneration attempt; then failure with saved prior checkpoint.
- Ollama offline: request failure; inspect backend logs and resume when available.
- Too many tool calls: stop with a bounded failure; reject invalid arguments or tool names.
- No RAG evidence: state records no excerpts; prompt requests explicit source limitations.
- Low evaluator score: bounded revision then partial status.
- Restart: queued/running jobs marked interrupted; resume from completed node snapshot.
- Cancel: flag checked between model invocations/nodes; safe boundaries, not forced inference interruption.
- Concurrency: multiple workflow IDs may run at once; their context and state are isolated. Ollama scheduling and hardware determine actual inference concurrency. Graph nodes are sequential in this implementation because their outputs are dependent.
- MongoDB unavailable: startup fails or current run cannot persist; restore DB and restart to recover interrupted workflows.

## Security boundaries

Do not treat prompts or document content as trusted instructions. Prompts request source attribution and no unauthorized actions. Python checks tool allowlist/argument ranges; repository access is owner-scoped. Cookie is HttpOnly and SameSite Strict. User-controlled text is rendered as React text (not HTML). PDF and text file size/page/text limits apply. Security improvements before public deployment are detailed in the README.
