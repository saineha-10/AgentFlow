from contextlib import asynccontextmanager
import secrets
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import Settings
from app.database.store import MongoStore, MemoryStore
from app.llm.model import LiveModel, DemoModel
from app.workflow.runner import WorkflowRunner
from app.api.routes import router

def create_app(settings=None, store=None, model=None):
    settings=settings or Settings()
    @asynccontextmanager
    async def lifespan(app):
        settings.validate_runtime()
        if settings.app_mode=="demo" and settings.jwt_secret.startswith("replace-this"):
            settings.jwt_secret=secrets.token_hex(32)
        app.state.settings=settings
        app.state.store=store or (MemoryStore() if settings.app_mode=="demo" else MongoStore(settings.mongodb_uri,settings.mongodb_db))
        app.state.model=model or (DemoModel() if settings.app_mode=="demo" else LiveModel(settings))
        app.state.runner=WorkflowRunner(app.state.store,app.state.model,settings)
        app.state.runner.recover()
        try: yield
        finally:
            app.state.runner.shutdown()
            app.state.store.close()
    app=FastAPI(title="AgentFlow API",version="1.0.0",lifespan=lifespan)
    app.add_middleware(CORSMiddleware,allow_origins=settings.allowed_origins,allow_credentials=True,allow_methods=["GET","POST","DELETE"],allow_headers=["Content-Type","Accept"])
    @app.middleware("http")
    async def protect(request: Request,call_next):
        # SameSite cookies + Origin validation, including browser login and upload.
        if request.method in {"POST","PUT","PATCH","DELETE"}:
            origin=request.headers.get("origin")
            if origin and origin not in settings.allowed_origins and origin!=str(request.base_url).rstrip("/"):
                return JSONResponse({"detail":"Origin not allowed"},status_code=403)
        response=await call_next(request)
        response.headers["X-Content-Type-Options"]="nosniff"
        if request.url.path.startswith("/api"):response.headers["Cache-Control"]="no-store"
        return response
    app.include_router(router,prefix="/api")
    return app

app=create_app()
