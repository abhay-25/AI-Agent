import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
from orchestrator import AGENTS, data_agent, calc_agent, route_query, run_agent_with_steps

app = FastAPI(title="Multi-Agent AI Orchestrator", version="1.0.0")


class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    response: str
    agent: str
    duration_ms: int
    steps: List[str] = []


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/agents")
def list_agents():
    return {
        "agents": [
            {"id": key, "name": meta["name"], "description": meta["description"]}
            for key, meta in AGENTS.items()
        ]
    }


@app.post("/api/query", response_model=QueryResponse)
def query(req: QueryRequest):
    start = time.time()
    try:
        response, agent_name, steps = route_query(req.query)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return QueryResponse(
        response=response,
        agent=agent_name,
        duration_ms=int((time.time() - start) * 1000),
        steps=steps,
    )


@app.post("/api/agents/data", response_model=QueryResponse)
def query_data_agent(req: QueryRequest):
    start = time.time()
    try:
        response, steps, _ = run_agent_with_steps(data_agent, req.query, "Data Agent")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return QueryResponse(
        response=response,
        agent="Data Agent",
        duration_ms=int((time.time() - start) * 1000),
        steps=steps,
    )


@app.post("/api/agents/calculator", response_model=QueryResponse)
def query_calculator_agent(req: QueryRequest):
    start = time.time()
    try:
        response, steps, _ = run_agent_with_steps(calc_agent, req.query, "Calculator Agent")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return QueryResponse(
        response=response,
        agent="Calculator Agent",
        duration_ms=int((time.time() - start) * 1000),
        steps=steps,
    )


@app.get("/")
def serve_frontend():
    return FileResponse("static/index.html")
