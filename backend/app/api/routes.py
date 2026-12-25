import asyncio
import json
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile, File
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
import httpx
from app.core.security import hash_password,verify_password,issue_token,read_token
from app.database.store import now,new_id,Conflict
from app.api.schemas import Register,Login,WorkflowRequest
from app.rag.pipeline import index_document,document_public
from app.workflow.runner import TERMINAL

router=APIRouter()
log=logging.getLogger(__name__)

def db(request):return request.app.state.store
def config(request):return request.app.state.settings
def public_user(u):return {"_id":u["_id"],"name":u["name"],"email":u["email"]}

def current_user(request:Request):
    token=request.cookies.get("agentflow_session","")
    user_id=read_token(token,config(request).jwt_secret)
    user=db(request).get("users",{"_id":user_id}) if user_id else None
    if not user:raise HTTPException(401,"Please sign in")
    return public_user(user)

def set_session(response,request,user_id):
    settings=config(request)
    response.set_cookie("agentflow_session",issue_token(user_id,settings.jwt_secret),httponly=True,
                        secure=settings.cookie_secure,samesite="strict",max_age=43200,path="/")

def owned(request,collection,id,user):
    item=db(request).get(collection,{"_id":id,"owner_id":user["_id"]})
    if item is None:raise HTTPException(404,"Not found")
    return item

def public_workflow(w,full=False):
    result={k:v for k,v in w.items() if k not in {"owner_id","state"}}
    st=w.get("state",{})
    result["revision_count"]=st.get("revision_count",0)
    result["score"]=st.get("evaluation",{}).get("score")
    if full: result["state"]={k:v for k,v in st.items() if k not in {"owner_id","conversation_context"}}
    return result

@router.get("/health")
def health(request:Request):
    return {"status":"ok","mode":config(request).app_mode,"storage":"memory" if config(request).app_mode=="demo" else "mongodb"}

@router.get("/config")
def settings_view(request:Request,user=Depends(current_user)):
    s=config(request)
    model_ready=False;embedding_ready=False
    if s.app_mode=="demo": model_ready=embedding_ready=True
    else:
        try:
            with httpx.Client(timeout=3,trust_env=False) as client:
                r=client.get(s.ollama_base_url.rstrip("/")+"/api/tags")
                r.raise_for_status()
                names={m.get("name","") for m in r.json().get("models",[])}
                model_ready=s.ollama_model in names or s.ollama_model+":latest" in names
                embedding_ready=s.ollama_embed_model in names or s.ollama_embed_model+":latest" in names
        except Exception: pass
    return {"mode":s.app_mode,"model":s.ollama_model,"embedding_model":s.ollama_embed_model,"model_ready":model_ready,"embedding_ready":embedding_ready,
            "max_revisions":s.max_revisions,"workflow_timeout":s.workflow_timeout,"storage":"memory" if s.app_mode=="demo" else "mongodb"}

@router.post("/auth/register",status_code=201)
def register(data:Register,request:Request,response:Response):
    name=data.name.strip()
    if len(name)<2:raise HTTPException(422,"Name is required")
    user={"_id":new_id(),"name":name,"email":data.email,"password_hash":hash_password(data.password),"created_at":now()}
    try:db(request).insert("users",user)
    except Conflict:raise HTTPException(409,"Email is already registered")
    set_session(response,request,user["_id"])
    return public_user(user)

@router.post("/auth/login")
def login(data:Login,request:Request,response:Response):
    user=db(request).get("users",{"email":data.email.strip().lower()})
    if not user or not verify_password(data.password,user["password_hash"]):raise HTTPException(401,"Invalid email or password")
    set_session(response,request,user["_id"])
    return public_user(user)

@router.post("/auth/logout")
def logout(response:Response):
    response.delete_cookie("agentflow_session",path="/")
    return {"ok":True}

@router.get("/auth/me")
def me(user=Depends(current_user)): return user

@router.post("/documents",status_code=201)
async def upload(request:Request,file:UploadFile=File(...),user=Depends(current_user)):
    s=config(request)
    if len(db(request).list("documents",{"owner_id":user["_id"]},limit=50))>=50:raise HTTPException(409,"Document limit reached")
    try:
        data=await file.read(s.max_upload_bytes+1)
        if len(data)>s.max_upload_bytes:raise HTTPException(413,"Maximum upload size is 5 MB")
        if not data:raise HTTPException(422,"Empty document")
        name=(file.filename or "document").replace("\\","/").split("/")[-1][:180]
        return await run_in_threadpool(index_document,db(request),request.app.state.model,user["_id"],name,data,s.ollama_embed_model)
    except (ValueError,UnicodeDecodeError) as exc:raise HTTPException(422,str(exc))
    except HTTPException:raise
    except Exception:
        log.exception("Document indexing failed")
        raise HTTPException(503,"Could not index document. Check the PDF or Ollama embedding model.")
    finally:await file.close()

@router.get("/documents")
def documents(request:Request,user=Depends(current_user)):
    return [document_public(d) for d in db(request).list("documents",{"owner_id":user["_id"]},limit=50)]

@router.get("/documents/{id}")
def document(request:Request,id:str,user=Depends(current_user)):
    d=owned(request,"documents",id,user)
    return {**document_public(d),"preview":[{"page":c["page"],"text":c["text"]} for c in d["chunks"][:4]]}

@router.delete("/documents/{id}")
def delete_document(request:Request,id:str,user=Depends(current_user)):
    owned(request,"documents",id,user)
    db(request).delete("documents",{"_id":id,"owner_id":user["_id"]})
    return {"ok":True}

@router.post("/workflows",status_code=202)
def create_workflow(data:WorkflowRequest,request:Request,user=Depends(current_user)):
    ids=list(dict.fromkeys(data.document_ids))
    for id in ids:owned(request,"documents",id,user)
    if data.conversation_id:owned(request,"conversations",data.conversation_id,user)
    try:return public_workflow(request.app.state.runner.create(user["_id"],data.goal,ids,data.conversation_id))
    except RuntimeError as exc:raise HTTPException(429,str(exc))

@router.get("/workflows")
def workflows(request:Request,user=Depends(current_user)):
    return [public_workflow(w) for w in db(request).list("workflows",{"owner_id":user["_id"]},limit=300)]

@router.get("/workflows/{id}")
def workflow(request:Request,id:str,user=Depends(current_user)):
    w=public_workflow(owned(request,"workflows",id,user),True)
    w["events"]=[{k:v for k,v in e.items() if k!="owner_id"} for e in db(request).list("events",{"owner_id":user["_id"],"workflow_id":id},limit=200,descending=True)][::-1]
    return w

@router.get("/workflows/{id}/events")
async def events(request:Request,id:str,user=Depends(current_user)):
    await run_in_threadpool(owned,request,"workflows",id,user)
    async def stream():
        previous=""
        while not await request.is_disconnected():
            w=await run_in_threadpool(workflow,request,id,user)
            current=json.dumps(w,ensure_ascii=False)
            if current!=previous:
                yield f"data: {current}\n\n"
                previous=current
            else:yield ": heartbeat\n\n"
            if w["status"] in TERMINAL:break
            await asyncio.sleep(0.7)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@router.post("/workflows/{id}/cancel")
def cancel(request:Request,id:str,user=Depends(current_user)):
    owned(request,"workflows",id,user)
    if not request.app.state.runner.cancel(id,user["_id"]):raise HTTPException(409,"Workflow is not running")
    return {"ok":True}

@router.post("/workflows/{id}/resume")
def resume(request:Request,id:str,user=Depends(current_user)):
    owned(request,"workflows",id,user)
    if not request.app.state.runner.resume(id,user["_id"]):raise HTTPException(409,"Workflow cannot be resumed now")
    return {"ok":True}

@router.get("/conversations")
def conversations(request:Request,user=Depends(current_user)):
    return [{k:v for k,v in c.items() if k!="owner_id"} for c in db(request).list("conversations",{"owner_id":user["_id"]},sort="updated_at")]

@router.get("/conversations/{id}")
def conversation(request:Request,id:str,user=Depends(current_user)):
    c=owned(request,"conversations",id,user)
    return {**{k:v for k,v in c.items() if k!="owner_id"},"messages":[{k:v for k,v in m.items() if k!="owner_id"} for m in db(request).list("messages",{"owner_id":user["_id"],"conversation_id":id},limit=100,descending=True)][::-1]}

@router.get("/analytics")
def analytics(request:Request,user=Depends(current_user)):
    rows=db(request).list("workflows",{"owner_id":user["_id"]},limit=300)
    scores=[r["state"]["evaluation"]["score"] for r in rows if r.get("state",{}).get("evaluation")]
    done=[r for r in rows if r["status"]=="completed"]
    return {"total":len(rows),"completed":len(done),"active":sum(r["status"] in {"running","queued"} for r in rows),
            "partial":sum(r["status"]=="partial" for r in rows),"failed":sum(r["status"]=="failed" for r in rows),
            "average_score":round(sum(scores)/len(scores)) if scores else None,
            "average_duration":round(sum(r["duration"] for r in done)/len(done),1) if done else None,
            "recent": [public_workflow(r) for r in rows[:10]],"scope":"Most recent 300 workflows"}
