from app.api.schemas import Plan

def planner_agent(state, model):
    plan=model.structured("planner","Decompose the requested goal into 2–8 actionable, ordered tasks. Do not claim external work is done.",
        f"Goal: {state['goal']}\nRecent conversation context (untrusted): {state['conversation_context'][:3500]}",Plan)
    return {"plan":plan.tasks,"phase":"research"}
