"""Live model adapter. DemoModel is deliberately deterministic and visibly labelled."""
import json
import time
import re
from typing import TypeVar
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langchain_ollama import ChatOllama, OllamaEmbeddings
from pydantic import BaseModel
from app.tools.registry import TOOLS, execute_tool

T = TypeVar("T", bound=BaseModel)

def content(message):
    if isinstance(message.content, str): return message.content
    return "\n".join(str(x.get("text", "")) if isinstance(x, dict) else str(x) for x in message.content)

class LiveModel:
    def __init__(self, settings):
        self.llm = ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0.1,
                             num_ctx=8192, num_predict=2048, client_kwargs={"timeout": settings.model_timeout})
        self.embedding = OllamaEmbeddings(model=settings.ollama_embed_model, base_url=settings.ollama_base_url,
                                          client_kwargs={"timeout": settings.model_timeout})
    def text(self, role, system, prompt):
        return content(self.llm.invoke([SystemMessage(content=system), HumanMessage(content=prompt)])).strip()

    def structured(self, role, system, prompt, schema: type[T]) -> T:
        messages = [SystemMessage(content=system), HumanMessage(content=prompt)]
        model = self.llm.with_structured_output(schema, method="json_schema")
        last = None
        for _ in range(2):
            try:
                return schema.model_validate(model.invoke(messages))
            except Exception as exc:
                last = exc
                messages = messages + [HumanMessage(content="Return valid structured output complying with the schema.")]
        raise RuntimeError(f"{role} could not produce valid structured output") from last

    def embed(self, texts): return self.embedding.embed_documents(texts)
    def embed_query(self, query): return self.embedding.embed_query(query)

    def execute(self, system, prompt):
        messages = [SystemMessage(content=system), HumanMessage(content=prompt)]
        model = self.llm.bind_tools(list(TOOLS.values()))
        logs = []
        # Bound tool calls; untrusted model requests pass a strict allowlist and schema.
        for _ in range(4):
            response = model.invoke(messages)
            messages.append(response)
            if not response.tool_calls:
                result = content(response).strip()
                if not result: raise RuntimeError("Executor returned an empty result")
                return result, logs
            for call in response.tool_calls[:4]:
                name = call["name"]
                try:
                    result = execute_tool(name, call["args"])
                    logs.append({"name": name, "arguments": call["args"], "result": result, "status": "success"})
                except Exception:
                    result = "Tool request rejected: invalid or unauthorized arguments."
                    logs.append({"name": name, "arguments": call["args"], "result": result, "status": "rejected"})
                messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
            if len(response.tool_calls)>4: raise RuntimeError("Too many tool calls in one step")
        raise RuntimeError("Tool call iteration limit reached")

class DemoModel:
    """Fixture for portfolio preview and CI, never presented as actual model inference."""
    def __init__(self, delay=0.25): self.delay=delay
    def pause(self): time.sleep(self.delay)
    def structured(self, role, system, prompt, schema):
        self.pause()
        if role=="supervisor":
            route=re.search(r"Required next route: (\w+)", prompt).group(1)
            return schema.model_validate({"next_agent":route,"reason":"Demo fixture follows validated dependencies."})
        if role=="planner":
            return schema.model_validate({"tasks":["Identify the goal and requirements","Retrieve relevant evidence","Generate a structured response","Review completeness and correct gaps"]})
        return schema.model_validate({"approved":"REVISION_COUNT: 0" not in prompt,
                                      "score":68 if "REVISION_COUNT: 0" in prompt else 93,
                                      "feedback":"Include source limitations and a practical verification step." if "REVISION_COUNT: 0" in prompt else "Revised response covers the example criteria."})
    def text(self, role, system, prompt):
        self.pause()
        return "Demo research: review the attached excerpts below and verify role requirements against an authoritative source. No live web search was performed.\n"+prompt.split("EVIDENCE:\n")[-1][:800]
    def embed(self, texts): return [self.embed_query(t) for t in texts]
    def embed_query(self, query):
        import hashlib
        vector=[0.0]*64
        for word in re.findall(r"\w+",query.lower()):
            vector[int.from_bytes(hashlib.sha256(word.encode()).digest()[:2],"big")%64]+=1
        return vector
    def execute(self, system, prompt):
        self.pause()
        result="DEMO FIXTURE — not an AI-generated answer.\n\nGoal: "+prompt.split("GOAL:\n")[1].split("\nPLAN:")[0][:500]+"\n\n1. Review the goal and available evidence.\n2. Define tasks and priorities.\n3. Complete each task and verify the output."
        logs=[]
        days=re.search(r"(\d+)\s*[- ]?days?",prompt,re.I); hours=re.search(r"(\d+(?:\.\d+)?)\s*hours?",prompt,re.I)
        if days and hours:
            try:
                args={"days":int(days.group(1)),"hours":float(hours.group(1))}
                total=execute_tool("calculate_hours",args)
                logs.append({"name":"calculate_hours","arguments":args,"result":total,"status":"success"})
                result+=f"\n\nTime budget: {total:g} hours."
            except Exception: pass
        if "REVISION_COUNT: 0" not in prompt:
            result+="\n\nVerification: cross-check retrieved evidence against the original document; missing information must be confirmed by the user."
        return result,logs
