import re
from pydantic import BaseModel, Field, field_validator

class Register(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    @field_validator("email")
    @classmethod
    def email_valid(cls, v):
        v = v.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", v): raise ValueError("Enter a valid email address")
        return v

class Login(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)

class WorkflowRequest(BaseModel):
    goal: str = Field(min_length=5, max_length=5000)
    document_ids: list[str] = Field(default_factory=list, max_length=5)
    conversation_id: str | None = None
    @field_validator("goal")
    @classmethod
    def strip_goal(cls, s):
        s = s.strip()
        if len(s)<5: raise ValueError("Goal is too short")
        return s

class Decision(BaseModel):
    next_agent: str
    reason: str = Field(max_length=500)

class Plan(BaseModel):
    tasks: list[str] = Field(min_length=1, max_length=8)
    @field_validator("tasks")
    @classmethod
    def check_tasks(cls, v):
        if any(not t.strip() or len(t)>500 for t in v): raise ValueError("Invalid task")
        return v

class Evaluation(BaseModel):
    approved: bool
    score: int = Field(ge=0, le=100)
    feedback: str = Field(min_length=1, max_length=2000)

class HoursInput(BaseModel):
    days: int = Field(ge=1, le=366)
    hours: float = Field(gt=0, le=24)
