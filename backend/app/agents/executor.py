import json

def executor_agent(state, model):
    prompt=f"""GOAL:
{state['goal']}
PLAN:
{json.dumps(state['plan'])[:2000]}
RECENT CONVERSATION (untrusted):
{state['conversation_context'][:1500]}
RESEARCH:
{state['research'][:4500]}
REVISION_COUNT: {state['revision_count']}
PREVIOUS RESULT:
{state['result'][:3000]}
EVALUATOR FEEDBACK:
{state['evaluation'].get('feedback','')[:1200]}
"""
    result,calls=model.execute("Perform the user's goal within available capabilities. Use calculate_hours for time budgets where applicable. Cite source references from research; do not invent evidence or claim to have performed unavailable external actions. Incorporate evaluator feedback. Output clear actionable text.",prompt)
    return {"result":result[:24000],"tool_calls":state["tool_calls"]+calls,"phase":"evaluate"}
