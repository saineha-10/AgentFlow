from app.api.schemas import Decision

ROUTES={"plan":"planner","research":"researcher","execute":"executor","evaluate":"evaluator","finished":"finish"}

def supervisor_agent(state, model):
    required=ROUTES[state["phase"]]
    decision=model.structured("supervisor",
        "You coordinate a bounded workflow. Return the required node and a concise explanation. Never invent completed steps.",
        f"Required next route: {required}\nGoal: {state['goal']}\nPhase: {state['phase']}\nRevision count: {state['revision_count']}",
        Decision)
    # The model's answer cannot bypass dependencies or security constraints.
    reason=decision.reason if decision.next_agent==required else "Model route rejected; dependency-safe route enforced."
    return {"next_agent":required,"routing_reason":reason}
