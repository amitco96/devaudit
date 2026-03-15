import hashlib
import logging
import time
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, HttpUrl

from app.agent.graph import compile_graph
from app.agent.state import AuditState

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory job store for Phase 1 (replace with Redis/SQS in Phase 3)
_jobs: dict[str, dict[str, Any]] = {}


class AuditRequest(BaseModel):
    repo_url: str


class AuditResponse(BaseModel):
    job_id: str
    status: str
    message: str


def _make_job_id(repo_url: str) -> str:
    ts = str(time.time()).encode()
    return hashlib.sha1(repo_url.encode() + ts).hexdigest()[:12]


def _run_audit(job_id: str, repo_url: str) -> None:
    _jobs[job_id]["status"] = "running"
    try:
        graph = compile_graph()
        initial_state: AuditState = {
            "repo_url": repo_url,
            "repo_id": "",
            "retrieved_chunks": [],
            "security_findings": [],
            "architecture_notes": "",
            "patches": [],
            "report_markdown": "",
            "current_node": "",
            "errors": [],
        }
        final_state = graph.invoke(initial_state)
        _jobs[job_id]["status"] = "completed"
        _jobs[job_id]["result"] = final_state
    except Exception as exc:
        logger.exception("Audit job %s failed", job_id)
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = str(exc)


@router.post("/audit", response_model=AuditResponse, status_code=202)
async def start_audit(request: AuditRequest, background_tasks: BackgroundTasks) -> AuditResponse:
    job_id = _make_job_id(request.repo_url)
    _jobs[job_id] = {"status": "queued", "repo_url": request.repo_url}
    background_tasks.add_task(_run_audit, job_id, request.repo_url)
    return AuditResponse(
        job_id=job_id,
        status="queued",
        message=f"Audit started. Poll GET /audit/{job_id} for results.",
    )


@router.get("/audit/{job_id}")
async def get_audit_result(job_id: str) -> dict[str, Any]:
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id!r} not found.")
    return job


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
