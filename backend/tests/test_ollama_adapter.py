"""Contract smoke test against a local fake HTTP endpoint (no actual inference)."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from app.core.config import Settings
from app.llm.model import LiveModel
from app.api.schemas import Plan

def test_live_adapter_http_contract():
    requests=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            req=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, req))
            if self.path=="/api/embed":
                values=req["input"]
                if isinstance(values,str): values=[values]
                response={"model":req["model"],"embeddings":[[1.0,0.0,0.5] for _ in values]}
            elif self.path=="/api/chat":
                messages=req["messages"]
                if req.get("format"):
                    message={"role":"assistant","content":json.dumps({"tasks":["Inspect goal","Prepare output"]})}
                elif req.get("tools") and not any(m["role"]=="tool" for m in messages):
                    message={"role":"assistant","content":"","tool_calls":[{"function":{"name":"calculate_hours","arguments":{"days":30,"hours":3}}}]}
                elif req.get("tools"):
                    message={"role":"assistant","content":"Verified total: 90 hours."}
                else:
                    message={"role":"assistant","content":"Research summary"}
                response={"model":req["model"],"created_at":"2026-01-01T00:00:00Z","message":message,"done":True,"done_reason":"stop","prompt_eval_count":10,"eval_count":10}
            else:
                self.send_error(404); return
            payload=(json.dumps(response)+"\n").encode()
            self.send_response(200)
            self.send_header("Content-Type","application/json" if not req.get("stream") else "application/x-ndjson")
            self.send_header("Content-Length",str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        model=LiveModel(Settings(app_mode="demo",ollama_base_url=f"http://127.0.0.1:{server.server_port}"))
        plan=model.structured("planner","Plan the goal","Test goal",Plan)
        assert plan.tasks==["Inspect goal","Prepare output"]
        assert model.embed(["a","b"])==[[1.0,0.0,0.5],[1.0,0.0,0.5]]
        assert model.text("researcher","Research","Test goal")=="Research summary"
        result,calls=model.execute("Execute","Calculate 30 days, 3 hours per day")
        assert result=="Verified total: 90 hours."
        assert calls[0]["result"]==90
        assert any(any(m["role"]=="tool" for m in req.get("messages",[])) for _,req in requests)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
