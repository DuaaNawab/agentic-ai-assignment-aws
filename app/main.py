"""Web API and web page for the agent."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from openai import RateLimitError
from pydantic import BaseModel, Field

import agent
import db

app = FastAPI(title="Agentic AI Assignment Assistant")

INDEX_FILE = "/opt/agentapp/app/static/index.html"


class Ask(BaseModel):
    message: str = Field(min_length=1, max_length=500)


@app.get("/")
def index():
    return FileResponse(INDEX_FILE)


@app.get("/health")
def health():
    try:
        db.ping()
    except Exception:
        raise HTTPException(status_code=500, detail="database not reachable")
    return {"web": "ok", "database": "connected"}


@app.post("/api/ask")
def ask(body: Ask):
    try:
        answer, steps = agent.run_agent(body.message)
    except RateLimitError:
        raise HTTPException(status_code=429, detail="The AI service is busy. Try again in a minute.")
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Agent error: " + type(exc).__name__)
    return {"answer": answer, "steps": steps}


@app.get("/api/tasks")
def get_tasks():
    return db.list_tasks("all")


@app.get("/api/history")
def get_history():
    return db.recent_runs()
