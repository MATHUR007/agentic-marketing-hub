import json, os
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from .kg import connect, load_kg
from .pipeline import run_pipeline

app = FastAPI(title="Agentic Marketing Workflow Hub")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("CORS_ORIGIN", "*")],
                   allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root():
    return {"name": "Agentic Marketing Workflow Hub", "docs": "/docs", "health": "/api/health"}

@app.get("/api/health")
def health():
    return {"ok": True, "mode": "live" if os.getenv("GROQ_API_KEY") else "mock"}

@app.get("/api/run")
def run(brief: str, stress: bool = False):
    if not 10 <= len(brief) <= 1500:
        raise HTTPException(422, "brief must be 10-1500 characters")
    kg = load_kg()

    def stream():
        with connect() as c:
            run_id = str(c.execute("insert into runs(brief) values (%s) returning id", (brief,)).fetchone()["id"])
            yield f"data: {json.dumps({'agent': 'run', 'status': 'started', 'data': {'run_id': run_id}})}\n\n"
            try:
                for e in run_pipeline(brief, kg, stress=stress):
                    c.execute("insert into run_events(run_id,agent,status,attempt,data) values (%s,%s,%s,%s,%s)",
                              (run_id, e["agent"], e["status"], e["attempt"], json.dumps(e["data"])))
                    if e["agent"] == "result":
                        c.execute("update runs set result=%s, status='needs_review' where id=%s",
                                  (json.dumps(e["data"]), run_id))
                    yield f"data: {json.dumps(e)}\n\n"
            except Exception as ex:  # surface failures to the UI instead of hanging
                yield f"data: {json.dumps({'agent': 'run', 'status': 'error', 'data': str(ex)})}\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream")

class Decision(BaseModel):
    action: str  # approve | reject | edit
    edited: dict | None = None

@app.post("/api/runs/{run_id}/decision")
def decide(run_id: str, d: Decision):
    if d.action not in ("approve", "reject", "edit"):
        raise HTTPException(422, "invalid action")
    status = {"approve": "approved", "reject": "rejected", "edit": "edited"}[d.action]
    with connect() as c:
        if not c.execute("update runs set status=%s where id=%s returning id", (status, run_id)).fetchone():
            raise HTTPException(404, "run not found")
        c.execute("insert into approvals(run_id,action,edited) values (%s,%s,%s)",
                  (run_id, d.action, json.dumps(d.edited) if d.edited else None))
    return {"run_id": run_id, "status": status}

@app.get("/api/runs/{run_id}/audit")
def audit(run_id: str):
    with connect() as c:
        events = c.execute("select agent,status,attempt,created_at from run_events where run_id=%s order by id", (run_id,)).fetchall()
        decisions = c.execute("select action,created_at from approvals where run_id=%s order by id", (run_id,)).fetchall()
    return {"events": events, "decisions": decisions}
