from langgraph.graph import StateGraph, START, END
from app.workflow.state import AgentState
from app.agents.supervisor import supervisor_agent
from app.agents.planner import planner_agent
from app.agents.researcher import researcher_agent
from app.agents.executor import executor_agent
from app.agents.evaluator import evaluator_agent

AGENTS=["supervisor","planner","researcher","executor","evaluator"]

def build_graph(model, store, embedding_model, before=lambda n,s:None, after=lambda n,s:None):
    """Persist an application-level checkpoint after each completed node.
    A rebuilt graph enters at Supervisor, which routes from the saved phase."""
    funcs={
        "supervisor":lambda s: supervisor_agent(s,model),
        "planner":lambda s: planner_agent(s,model),
        "researcher":lambda s: researcher_agent(s,model,store,embedding_model),
        "executor":lambda s: executor_agent(s,model),
        "evaluator":lambda s: evaluator_agent(s,model),
    }
    def wrap_node(name, fn):
        def node(state):
            before(name,state)
            result=fn(state)
            after(name,{**state,**result})
            return result
        return node
    graph=StateGraph(AgentState)
    for name,fn in funcs.items():
        graph.add_node(name,wrap_node(name,fn))
    graph.add_edge(START,"supervisor")
    graph.add_conditional_edges("supervisor",lambda s:s["next_agent"],{"planner":"planner","researcher":"researcher","executor":"executor","evaluator":"evaluator","finish":END})
    for worker in AGENTS[1:]: graph.add_edge(worker,"supervisor")
    return graph.compile()
