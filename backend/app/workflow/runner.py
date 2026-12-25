"""Single-process job manager with bounded threads and durable MongoDB snapshots.
Run one API worker; interrupted runs can resume from their last completed node."""
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from threading import RLock, Event
from app.database.store import new_id, now
from app.workflow.graph import build_graph, AGENTS
from app.workflow.state import initial_state

log=logging.getLogger(__name__)
TERMINAL={"completed","partial","failed","cancelled","interrupted"}

class Cancelled(Exception): pass
class Deadline(Exception): pass

class WorkflowRunner:
    def __init__(self,store,model,settings):
        self.store=store; self.model=model; self.settings=settings
        self.pool=ThreadPoolExecutor(max_workers=settings.max_workers,thread_name_prefix="agentflow")
        self.lock=RLock(); self.cancel_flags={}; self.futures={}
    def recover(self):
        for status in ("queued","running"):
            for w in self.store.list("workflows",{"status":status},limit=10000):
                self.store.update("workflows",{"_id":w["_id"],"status":status},{"status":"interrupted","error":"Server restarted; resume from the last checkpoint.","updated_at":now()})
    def event(self,wf,owner,agent,kind,message):
        self.store.insert("events",{"_id":new_id(),"owner_id":owner,"workflow_id":wf,"agent":agent,"kind":kind,"message":message,"created_at":now()})
    def create(self,owner,goal,ids,conversation_id=None):
        with self.lock:
            if len(self.futures)>=32: raise RuntimeError("Workflow queue is full; try again later.")
            if not conversation_id:
                conversation_id=new_id()
                self.store.insert("conversations",{"_id":conversation_id,"owner_id":owner,"title":goal[:80],"created_at":now(),"updated_at":now()})
            context_rows=self.store.list("messages",{"owner_id":owner,"conversation_id":conversation_id},limit=8)
            context="\n".join(f"{m['role']}: {m['content'][:1200]}" for m in reversed(context_rows))[:7000]
            id=new_id()
            item={"_id":id,"owner_id":owner,"goal":goal,"document_ids":ids,"conversation_id":conversation_id,
                  "status":"queued","current_agent":None,"agent_status":{n:"waiting" for n in AGENTS},"max_revisions":self.settings.max_revisions,
                  "created_at":now(),"updated_at":now(),"duration":0,"error":None,"mode":self.settings.app_mode}
            item["state"]=initial_state(item,context)
            self.store.insert("workflows",item)
            self.store.insert("messages",{"_id":new_id(),"owner_id":owner,"conversation_id":conversation_id,"workflow_id":id,"role":"user","content":goal,"created_at":now()})
            self.store.update("conversations",{"_id":conversation_id,"owner_id":owner},{"updated_at":now()})
            self.event(id,owner,None,"queued","Workflow queued")
            self._submit(id,owner)
            return item
    def _submit(self,id,owner):
        flag=Event()
        self.cancel_flags[id]=flag
        future=self.pool.submit(self.run,id,owner,flag)
        self.futures[id]=future
        future.add_done_callback(lambda _: self._cleanup(id))
    def _cleanup(self,id):
        with self.lock:
            self.futures.pop(id,None); self.cancel_flags.pop(id,None)
    def resume(self,id,owner):
        with self.lock:
            w=self.store.get("workflows",{"_id":id,"owner_id":owner})
            if not w or w["status"] not in {"failed","interrupted","cancelled"} or id in self.futures: return False
            if len(self.futures)>=32: return False
            self.store.update("workflows",{"_id":id,"owner_id":owner},{"status":"queued","error":None,"updated_at":now()})
            self.event(id,owner,None,"queued","Resuming from last completed node")
            self._submit(id,owner)
            return True
    def cancel(self,id,owner):
        with self.lock:
            w=self.store.get("workflows",{"_id":id,"owner_id":owner})
            if not w or w["status"] in TERMINAL or id not in self.cancel_flags: return False
            self.cancel_flags[id].set()
            self.event(id,owner,None,"cancel_requested","Cancellation requested; current inference may finish first")
            return True
    def run(self,id,owner,flag):
        query={"_id":id,"owner_id":owner}
        start=time.monotonic()
        w=self.store.get("workflows",query)
        if not w:return
        agent_status=w["agent_status"].copy()
        agent_status={n:("waiting" if v in ("running","failed") else v) for n,v in agent_status.items()}
        current=None
        def save(**kwargs):
            if not self.store.update("workflows",query,{**kwargs,"updated_at":now(),"duration":round(w.get("duration",0)+time.monotonic()-start,1)}):
                raise RuntimeError("Workflow not found")
        def check():
            if flag.is_set(): raise Cancelled()
            if time.monotonic()-start>self.settings.workflow_timeout: raise Deadline()
        def before(name,state):
            nonlocal current
            check(); current=name
            agent_status[name]="running"
            save(status="running",current_agent=name,agent_status=agent_status.copy())
            self.event(id,owner,name,"started",f"{name.title()} started")
        def after(name,state):
            check()
            agent_status[name]="completed"
            if name=="evaluator" and not state["evaluation"].get("approved"):
                agent_status[name]="review"
                if state["phase"]=="execute": agent_status["executor"]="waiting"
            save(state=state,agent_status=agent_status.copy())
            if name=="supervisor": message=f"Routes to {state['next_agent']}: {state['routing_reason']}"
            elif name=="planner": message=f"Planned {len(state['plan'])} tasks"
            elif name=="researcher": message=f"Retrieved {len(state['evidence'])} document excerpts"
            elif name=="executor": message=f"Draft generated; {len(state['tool_calls'])} tool calls recorded"
            else: message=f"Evaluation score {state['evaluation']['score']}; "+("approved" if state["evaluation"]["approved"] else "revision required" if state["phase"]=="execute" else "revision limit reached")
            self.event(id,owner,name,"completed" if agent_status[name]=="completed" else "review",message)
        try:
            check()
            graph=build_graph(self.model,self.store,self.settings.ollama_embed_model,before,after)
            state=graph.invoke(w["state"],config={"recursion_limit":50})
            check()
            status="completed" if state["evaluation"].get("approved") else "partial"
            # Idempotent assistant message makes retries safe if a crash occurs near completion.
            msgid=id+"-result"
            if not self.store.get("messages",{"_id":msgid,"owner_id":owner}):
                self.store.insert("messages",{"_id":msgid,"owner_id":owner,"conversation_id":w["conversation_id"],"workflow_id":id,"role":"assistant","content":state["result"],"created_at":now()})
            self.store.update("conversations",{"_id":w["conversation_id"],"owner_id":owner},{"updated_at":now()})
            self.event(id,owner,None,status,"Workflow finished" if status=="completed" else "Partial result: evaluator did not approve before revision limit")
            save(status=status,current_agent=None,state=state,agent_status=agent_status)
        except Cancelled:
            if current and agent_status[current]=="running": agent_status[current]="waiting"
            save(status="cancelled",current_agent=None,error="Cancelled by user",agent_status=agent_status)
            self.event(id,owner,current,"cancelled","Workflow cancelled at safe boundary")
        except Deadline:
            if current and agent_status[current]=="running": agent_status[current]="failed"
            save(status="failed",current_agent=None,error="Workflow time limit exceeded; resume if needed",agent_status=agent_status)
            self.event(id,owner,current,"failed","Workflow timed out")
        except Exception:
            log.exception("Workflow %s failed",id)
            if current: agent_status[current]="failed"
            try:
                save(status="failed",current_agent=None,error="Agent execution failed. Check Ollama, selected models, database, and backend logs; then resume.",agent_status=agent_status)
                self.event(id,owner,current,"failed","Agent execution failed; checkpoint retained")
            except Exception: log.exception("Could not persist failure; restart backend to recover")
    def shutdown(self):
        with self.lock:
            flags=list(self.cancel_flags.values())
        for flag in flags: flag.set()
        self.pool.shutdown(wait=True,cancel_futures=False)
