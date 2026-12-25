# AgentFlow interview preparation

**What is it?** A goal-driven multi-agent AI system using a pretrained local LLM and a graph workflow. It plans, retrieves evidence, produces results, and evaluates/revises them.

**Are the agents separate LLMs?** No. Five custom Python functions use the same ChatOllama adapter with role-specific instructions. LangGraph invokes them as nodes; actual inference concurrency depends on Ollama and hardware.

**LangChain vs LangGraph?** LangChain handles chat/embedding interfaces, messages, structured responses, retrieval building blocks and tools. LangGraph manages nodes, state transitions and conditional routing.

**How does RAG work?** PDF or TXT extraction → overlapping chunks → Ollama embeddings → MongoDB chunk records → query embedding → cosine scoring → top excerpts → grounded research prompt. The repository's implementation scores only the selected documents and does not use Atlas Vector Search.

**Does the LLM run tools?** It requests a structured call; Python checks the allowlist and Pydantic schema, computes the result, and returns a ToolMessage. There is no unrestricted shell or code execution.

**Who controls execution?** A supervisor proposes a next route. A deterministic dependency policy enforces the allowed worker, and LangGraph schedules it. Planner, researcher, executor and evaluator each return to supervisor.

**How does memory work?** Short-term state lives in the workflow; bounded recent messages from the conversation are retrieved from MongoDB into new workflow input. Full completed-node snapshots are persisted for recovery.

**What happens after a rejected result?** The evaluator supplies structured feedback. Supervisor routes to executor for revision within a configured limit; if still rejected, the system returns a partial result and shows that status instead of pretending approval.

**What happens if a model fails?** Request timeout/validation and controlled failure preserve the prior checkpoint. Resume reruns the next unfinished node.

**How are updates streamed?** The API returns a workflow ID immediately. A bounded worker runs the graph. SSE emits snapshots and the React interface updates agent status and logs. Polling provides a fallback.

**Why MongoDB?** Flexible nested document state suits plans, evaluation, model outputs and embeddings. It also supports unique email and owner-scoped indexes.

**What are the limitations?** Local model quality and hardware, sequential dependent nodes, LLM evaluation uncertainty, bounded document scoring, no external web search, no OCR, and single-process execution. Explain these accurately. Demo mode is a fixture and not evidence of actual inference.
