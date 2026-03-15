# DevAudit — Claude Code Context

## What This Project Is
Autonomous codebase intelligence agent. User pastes a GitHub URL →
agent ingests the repo via RAG, audits it via LangGraph multi-agent flow,
and produces a security report + optional PR with fixes.

## Key Architecture Decisions
- LangGraph StateGraph with 5 nodes: Planner, SecurityAuditor, ArchitectureAnalyst, CodeFixer, ReportWriter
- RAG via LangChain + Chroma (local dev) → OpenSearch Serverless (AWS/Phase 3)
- MCP tools: GitHub, FileSystem, WebSearch (Phase 2)
- FastAPI backend, React frontend, WebSocket for live agent status (Phase 3)
- ECS Fargate for backend, S3+CloudFront for frontend (Phase 3)
- All secrets via AWS Secrets Manager in prod — never env vars in code
- LangSmith enabled for agent tracing (set LANGCHAIN_TRACING_V2=true)

## State Schema
```python
class Finding(TypedDict):
    severity: str        # CRITICAL | HIGH | MEDIUM | LOW | INFO
    category: str        # injection | auth | crypto | dependency | exposure
    file_path: str
    line_hint: str
    description: str
    recommendation: str
    cwe_id: str

class AuditState(TypedDict):
    repo_url: str
    repo_id: str
    retrieved_chunks: List[Document]
    security_findings: List[Finding]
    architecture_notes: str
    patches: List[Patch]
    report_markdown: str
    current_node: str
    errors: List[str]
```

## Current Phase
Phase 1 — RAG Pipeline + LangGraph Skeleton (local dev only)

## Completed Checkpoints
- [ ] v0.1-rag-and-graph

## Known Issues / Decisions Pending
- Phase 1 uses Chroma locally; Phase 3 replaces with OpenSearch Serverless
- ArchitectureAnalyst, CodeFixer nodes are stubs in Phase 1
- ReportWriter is a minimal stub in Phase 1

## Test Command
```bash
cd backend && pytest tests/ -q
```

## Run Command
```bash
cd backend && uvicorn app.main:app --reload
```

## Deploy Command (Phase 3)
```bash
cd infra/terraform && terraform apply -var-file=prod.tfvars
```

## LangGraph Node Import Pattern (v1.x)
```python
from langgraph.graph import StateGraph, END
from langgraph.graph.state import CompiledStateGraph
```
