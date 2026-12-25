from app.api.schemas import Evaluation

def evaluator_agent(state, model):
    evaluation=model.structured("evaluator",
        "Review result against the original goal, evidence and plan. Mark approved only if sufficiently complete, grounded and practical. A score is a model judgment, not a factual guarantee. Give concrete feedback.",
        f"Goal: {state['goal']}\nPlan: {str(state['plan'])[:2000]}\nEvidence summary: {state['research'][:4500]}\nTool results: {str(state['tool_calls'])[:1200]}\nResult: {state['result'][:8000]}\nREVISION_COUNT: {state['revision_count']}",Evaluation)
    data=evaluation.model_dump()
    if evaluation.approved and evaluation.score>=75:
        return {"evaluation":data,"phase":"finished"}
    data["approved"]=False
    if state["revision_count"]>=state["max_revisions"]:
        return {"evaluation":data,"phase":"finished"}
    return {"evaluation":data,"revision_count":state["revision_count"]+1,"phase":"execute"}
