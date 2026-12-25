import time
import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.config import Settings
from app.database.store import MemoryStore
from app.llm.model import DemoModel, LiveModel
from app.rag.pipeline import cosine, extract
from app.tools.registry import execute_tool
from app.workflow.graph import build_graph
from app.workflow.state import initial_state

def client(model=None,store=None):
    return TestClient(create_app(Settings(app_mode="demo",jwt_secret="test-secret-only-for-automated-tests",max_workers=1),store=store,model=model or DemoModel(delay=0)))

def register(c,email="test@example.com"):
    r=c.post("/api/auth/register",json={"name":"Demo User","email":email,"password":"test-password-123"})
    assert r.status_code==201,r.text
    return r.json()

def wait(c,id,limit=8):
    for _ in range(int(limit*40)):
        r=c.get("/api/workflows/"+id)
        assert r.status_code==200
        w=r.json()
        if w["status"] in {"completed","partial","failed","cancelled","interrupted"}:return w
        time.sleep(.025)
    raise AssertionError("Workflow did not complete")

def test_auth_and_origin():
    with client() as c:
        assert c.get("/api/auth/me").status_code==401
        u=register(c)
        assert c.get("/api/auth/me").json()==u
        assert c.post("/api/auth/register",json={"name":"Demo User","email":"test@example.com","password":"test-password-123"}).status_code==409
        assert c.post("/api/workflows",headers={"Origin":"https://unknown.example"},json={"goal":"A sample goal"}).status_code==403
        assert c.post("/api/auth/logout").status_code==200
        assert c.get("/api/auth/me").status_code==401
        assert c.post("/api/auth/login",json={"email":"test@example.com","password":"wrong"}).status_code==401
        assert c.post("/api/auth/login",json={"email":"test@example.com","password":"test-password-123"}).status_code==200

def test_full_workflow_rag_tools_revision_conversation_and_isolation():
    with client() as c:
        register(c)
        d=c.post("/api/documents",files={"file":("resume.txt",b"Java Python React. SQL DBMS target requirements.","text/plain")})
        assert d.status_code==201,d.text
        doc=d.json()["_id"]
        assert d.json()["chunk_count"]>0
        assert "chunks" not in d.json()
        r=c.post("/api/workflows",json={"goal":"Analyze resume and create 30 days plan at 3 hours per day","document_ids":[doc]})
        assert r.status_code==202,r.text
        id=r.json()["_id"]
        w=wait(c,id)
        assert w["status"]=="completed",w
        assert w["state"]["revision_count"]==1
        assert w["state"]["evaluation"]["approved"] is True
        assert w["state"]["evidence"][0]["source"]=="resume.txt"
        assert w["state"]["tool_calls"][0]["result"]==90
        assert "DEMO FIXTURE" in w["state"]["result"]
        assert set(w["agent_status"].values())=={"completed"}
        assert any(e["kind"]=="review" for e in w["events"])
        assert c.get("/api/analytics").json()["completed"]==1
        conv=c.get("/api/conversations/"+w["conversation_id"]).json()
        assert len(conv["messages"])==2
        assert c.post("/api/workflows",json={"goal":"Review the previous plan","conversation_id":w["conversation_id"]}).status_code==202
        assert c.get("/api/workflows/"+id+"/events").status_code==200
        c.post("/api/auth/logout")
        register(c,"other@example.com")
        assert c.get("/api/workflows/"+id).status_code==404
        assert c.get("/api/documents/"+doc).status_code==404
        assert c.get("/api/conversations/"+w["conversation_id"]).status_code==404
        assert c.post("/api/workflows",json={"goal":"Other user request","document_ids":[doc]}).status_code==404

def test_invalid_upload_and_tool_validation():
    with client() as c:
        register(c)
        assert c.post("/api/documents",files={"file":("file.exe",b"hello","application/octet-stream")}).status_code==422
        assert c.post("/api/documents",files={"file":("empty.txt",b" ","text/plain")}).status_code==422
        assert c.post("/api/workflows",json={"goal":"  "}).status_code==422
    assert execute_tool("calculate_hours",{"days":30,"hours":3})==90
    with pytest.raises(ValueError):execute_tool("calculate_hours",{"days":-1,"hours":3})
    with pytest.raises(ValueError):execute_tool("shell",{})

def test_checkpoint_resume_after_failure():
    class FailingOnce(DemoModel):
        fail=True
        def execute(self,*args):
            if self.fail:
                self.fail=False
                raise RuntimeError("Fixture transient error")
            return super().execute(*args)
    with client(FailingOnce(delay=0)) as c:
        register(c)
        id=c.post("/api/workflows",json={"goal":"Create a 30 days plan with 3 hours daily"}).json()["_id"]
        result=wait(c,id)
        assert result["status"]=="failed"
        assert result["state"]["phase"]=="execute"
        for _ in range(20):
            r=c.post("/api/workflows/"+id+"/resume")
            if r.status_code==200:break
            time.sleep(.025)
        assert r.status_code==200,r.text
        result=wait(c,id)
        assert result["status"]=="completed"
        assert len([e for e in result["events"] if e["agent"]=="planner" and e["kind"]=="started"])==1

def test_cancel():
    with client(DemoModel(delay=.12)) as c:
        register(c)
        id=c.post("/api/workflows",json={"goal":"Create a study plan"}).json()["_id"]
        r=c.post("/api/workflows/"+id+"/cancel")
        assert r.status_code==200
        assert wait(c,id)["status"]=="cancelled"

def test_revision_limit_partial():
    s=Settings(app_mode="demo",jwt_secret="test-secret-only-for-automated-tests",max_revisions=0)
    with TestClient(create_app(s,model=DemoModel(delay=0))) as c:
        register(c)
        id=c.post("/api/workflows",json={"goal":"Create a study plan"}).json()["_id"]
        w=wait(c,id)
        assert w["status"]=="partial"
        assert w["state"]["revision_count"]==0

def test_cosine_and_extract():
    assert cosine([1,0],[1,0])==pytest.approx(1)
    assert cosine([1,0],[0,1])==pytest.approx(0)
    assert extract("test.txt",b"Hello")==[(1,"Hello")]

def test_live_model_construction():
    model=LiveModel(Settings(app_mode="demo"))
    assert model.llm.model=="qwen2.5:3b"
    assert model.embedding.model=="nomic-embed-text"
