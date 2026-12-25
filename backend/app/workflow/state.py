from typing import TypedDict, NotRequired

class AgentState(TypedDict):
    workflow_id: str
    owner_id: str
    goal: str
    document_ids: list[str]
    conversation_context: str
    max_revisions: int
    revision_count: int
    phase: str
    next_agent: str
    plan: list[str]
    evidence: list[dict]
    research: str
    result: str
    tool_calls: list[dict]
    evaluation: dict
    routing_reason: str

def initial_state(workflow, context=""):
    return {"workflow_id":workflow["_id"],"owner_id":workflow["owner_id"],"goal":workflow["goal"],
            "document_ids":workflow["document_ids"],"conversation_context":context,"max_revisions":workflow["max_revisions"],
            "revision_count":0,"phase":"plan","next_agent":"","plan":[],"evidence":[],"research":"","result":"",
            "tool_calls":[],"evaluation":{},"routing_reason":""}
