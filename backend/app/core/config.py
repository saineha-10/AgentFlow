from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_mode: Literal["live", "demo"] = "live"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "agentflow"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_embed_model: str = "nomic-embed-text"
    jwt_secret: str = "replace-this-with-a-long-random-secret"
    cookie_secure: bool = False
    allowed_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    model_timeout: int = Field(120, ge=5, le=300)
    workflow_timeout: int = Field(600, ge=30, le=3600)
    max_workers: int = Field(2, ge=1, le=4)
    max_upload_bytes: int = 5 * 1024 * 1024
    max_revisions: int = Field(2, ge=0, le=3)

    def validate_runtime(self):
        if self.app_mode == "live" and (len(self.jwt_secret) < 32 or self.jwt_secret.startswith("replace-this")):
            raise RuntimeError("Set JWT_SECRET to a random secret of at least 32 characters in backend/.env.")
