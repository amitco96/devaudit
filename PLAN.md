# DevAudit — Autonomous Codebase Intelligence Agent
## Master Plan for Claude Code (Plan Mode Entry Point)

---

## 0. Before You Write a Single Line of Code

### Claude Code Setup Checklist
Run these once at the start of the very first session:

```bash
# Install Context7 plugin for live LangChain + AWS docs
claude plugin install context7

# Verify Docker, AWS CLI, Terraform are available
docker --version && aws --version && terraform --version

# Set up git identity if not already done
git config --global user.name "Amit"
git config --global user.email "<30amit12@gmail.com>"
```

### Hooks — Wire These Up Before Coding Starts
Create `.claude/hooks.json` in the project root:

```json
{
  "hooks": {
    "after_file_write": [
      {
        "match": "**/*.py",
        "command": "cd backend && pytest tests/ -q --tb=short 2>&1 | tail -20"
      }
    ],
    "after_file_write_frontend": [
      {
        "match": "**/*.tsx",
        "command": "cd frontend && npm run lint 2>&1 | tail -10"
      }
    ],
    "before_git_commit": [
      {
        "command": "cd backend && pytest tests/ -q && echo 'All tests passed — safe to commit'"
      }
    ]
  }
}
```

> **Why:** pytest runs automatically after every Python file write. No manual test execution needed. Before every commit, tests must pass — enforced, not optional.

### /memory — Set Project Context Once, Never Re-Explain
At the start of every new Claude Code session, load this memory block:

```
/memory set devaudit_context "
Project: DevAudit — autonomous codebase intelligence agent.
Stack: LangGraph (orchestration), LangChain (RAG + chains), MCP (tools: GitHub/FS/web),
Claude Code SDK (code analysis), FastAPI (backend), React (frontend).
AWS: ECS Fargate, SQS, OpenSearch Serverless, ECR, Secrets Manager, ElastiCache, CloudWatch, X-Ray.
IaC: Terraform. CI/CD: GitHub Actions with OIDC auth.
LangSmith enabled for agent tracing.
Python 3.11. All secrets via Secrets Manager — never hardcoded.
IAM least-privilege per ECS task and Lambda.
Tests in /backend/tests/, pytest, hooks auto-run after every .py write.
"
```

---

## 1. Project Architecture

### System Flow
```
User pastes GitHub URL
        │
        ▼
[Ingestion Service] ← ECS Task (on-demand)
  LangChain loaders → chunk → embed → OpenSearch
        │
        ▼
[LangGraph Orchestrator] ← FastAPI triggers via SQS
  ┌─────────────────────────────────┐
  │  Planner Node                   │
  │     ↓                           │
  │  SecurityAuditor Node           │
  │     ↓              ↘            │
  │  ArchitectureAnalyst Node       │
  │     ↘              ↓            │
  │       CodeFixer Node            │
  │           ↓                     │
  │       ReportWriter Node         │
  └─────────────────────────────────┘
        │
        ▼
[MCP Tool Layer]
  - GitHub MCP → open PRs, read issues
  - FileSystem MCP → write patched files
  - Web Search MCP → CVE lookup, package vulns
        │
        ▼
[Claude Code SDK] — code analysis + patch generation
        │
        ▼
[FastAPI] → WebSocket → React UI (live agent status)
```

### LangGraph State Schema (design this before implementing)
```python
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
> **Learning checkpoint:** Before implementing, understand why LangGraph uses TypedDict for state and how conditional edges work. Read: https://langchain-ai.github.io/langgraph/concepts/

---

## 2. Project Structure

```
devaudit/
├── PLAN.md                        ← this file
├── CLAUDE.md                      ← Claude Code session context (auto-read)
├── .claude/
│   └── hooks.json                 ← auto-pytest + lint hooks
├── backend/
│   ├── app/
│   │   ├── main.py                ← FastAPI entrypoint
│   │   ├── api/
│   │   │   ├── routes.py          ← REST + WebSocket endpoints
│   │   ├── agent/
│   │   │   ├── graph.py           ← LangGraph StateGraph definition
│   │   │   ├── nodes/
│   │   │   │   ├── planner.py
│   │   │   │   ├── security_auditor.py
│   │   │   │   ├── architecture_analyst.py
│   │   │   │   ├── code_fixer.py
│   │   │   │   └── report_writer.py
│   │   │   └── state.py           ← AuditState TypedDict
│   │   ├── rag/
│   │   │   ├── ingestion.py       ← LangChain loaders + splitters
│   │   │   ├── embeddings.py      ← embedding pipeline
│   │   │   └── retriever.py      ← RAG retriever chain
│   │   ├── mcp/
│   │   │   ├── github_tools.py
│   │   │   ├── filesystem_tools.py
│   │   │   └── websearch_tools.py
│   │   └── config.py              ← all config from env/Secrets Manager
│   ├── tests/
│   │   ├── test_graph.py
│   │   ├── test_rag.py
│   │   └── test_mcp.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── RepoInput.tsx
│   │   │   ├── AgentStatusPanel.tsx  ← live WebSocket feed
│   │   │   ├── GraphVisualization.tsx ← LangGraph node diagram
│   │   │   └── ReportViewer.tsx
│   └── Dockerfile
├── infra/
│   ├── terraform/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── ecs.tf
│   │   ├── opensearch.tf
│   │   ├── sqs.tf
│   │   ├── secrets.tf
│   │   ├── iam.tf                 ← least-privilege per service
│   │   └── cloudwatch.tf
│   └── docker-compose.yml         ← local dev environment
└── .github/
    └── workflows/
        ├── ci.yml                 ← lint + test on every PR
        └── deploy.yml             ← build + push ECR + ECS deploy on main
```

---

## 3. CLAUDE.md — Auto-Read Context File

Claude Code reads this file automatically at session start. Keep it updated.

```markdown
# DevAudit — Claude Code Context

## What This Project Is
Autonomous codebase intelligence agent. User pastes a GitHub URL →
agent ingests the repo via RAG, audits it via LangGraph multi-agent flow,
and produces a security report + optional PR with fixes.

## Key Architecture Decisions
- LangGraph StateGraph with 5 nodes: Planner, SecurityAuditor, ArchitectureAnalyst, CodeFixer, ReportWriter
- RAG via LangChain + OpenSearch Serverless (AWS)
- MCP tools: GitHub, FileSystem, WebSearch
- FastAPI backend, React frontend, WebSocket for live agent status
- ECS Fargate for backend, S3+CloudFront for frontend
- All secrets via AWS Secrets Manager — never env vars in code
- LangSmith enabled for agent tracing (set LANGCHAIN_TRACING_V2=true)

## Current Phase
[UPDATE THIS EACH SESSION]

## Completed Checkpoints
[UPDATE THIS EACH SESSION]

## Known Issues / Decisions Pending
[UPDATE THIS EACH SESSION]

## Test Command
cd backend && pytest tests/ -q

## Deploy Command
cd infra/terraform && terraform apply -var-file=prod.tfvars
```

---

## 4. Build Phases

---

### Phase 1 — RAG Pipeline + LangGraph Skeleton (Week 1)
**Goal:** Agent runs locally. Paste a repo URL, get a structured audit response.

#### Tasks
- [ ] Initialize repo, set up Python 3.11 venv, install LangChain + LangGraph
- [ ] `ingestion.py` — clone repo, load files via `GenericLoader`, split with `RecursiveCharacterTextSplitter` (chunk for code)
- [ ] `embeddings.py` — embed with `OpenAIEmbeddings` or `BedrockEmbeddings`, store in local Chroma for dev
- [ ] `retriever.py` — LangChain retriever chain, top-k relevant chunks per query
- [ ] `state.py` — define `AuditState` TypedDict
- [ ] `graph.py` — wire all 5 nodes into `StateGraph`, define edges + conditional routing
- [ ] Stub each node (returns dummy data) so the full graph runs end to end
- [ ] Implement `SecurityAuditorNode` fully — retrieves code chunks, prompts Claude for findings
- [ ] FastAPI `POST /audit` endpoint triggers graph, returns job ID
- [ ] Tests: `test_rag.py` (ingestion pipeline), `test_graph.py` (graph executes all nodes)

#### Checkpoint
```bash
git tag v0.1-rag-and-graph
```
> Do not proceed to Phase 2 until: `pytest` is green, graph runs end to end locally, and you can explain what each LangGraph node does and why conditional edges exist.

#### Learning Targets This Phase
- LangGraph: StateGraph, nodes, edges, conditional routing, checkpointers
- LangChain: document loaders, text splitters, retriever interface
- RAG: why chunking strategy matters for code (functions vs arbitrary splits)

---

### Phase 2 — MCP + Claude Code SDK + Full Agent Loop (Week 2)
**Goal:** Agent can read real repos, call real tools, generate real patches.

#### Sub-Agents (run in parallel — instruct Claude Code explicitly)
> **Claude Code instruction:** *"Spin up two subagents: one implements the MCP tool integrations in `/backend/app/mcp/`, the other implements the remaining LangGraph nodes (ArchitectureAnalyst, CodeFixer, ReportWriter). Run them in parallel and merge."*

**Subagent A — MCP Tools**
- [ ] `github_tools.py` — GitHub MCP server: clone, read issues, open PRs
- [ ] `filesystem_tools.py` — FS MCP: write patched files to temp dir
- [ ] `websearch_tools.py` — web search MCP: CVE lookup, npm/pip vuln check
- [ ] Wire MCP tools into LangGraph nodes via `ToolNode`
- [ ] Tests: `test_mcp.py` — mock tool calls, verify schema

**Subagent B — Remaining Nodes**
- [ ] `architecture_analyst.py` — analyzes dependency graph, entry points, data flow
- [ ] `code_fixer.py` — uses Claude Code SDK to generate patches for findings
- [ ] `report_writer.py` — compiles findings + patches into structured markdown report
- [ ] LangSmith tracing enabled — verify all nodes appear in trace dashboard

#### Checkpoint
```bash
git tag v0.2-mcp-and-full-agent
```
> Do not proceed until: full agent loop runs on a real public GitHub repo (use your IAM classifier repo as test input), LangSmith shows all nodes executing, at least one real security finding is produced.

#### Learning Targets This Phase
- MCP: what the protocol actually is (tool schema, server/client model)
- Claude Code SDK: how it differs from vanilla Claude API for code tasks
- LangSmith: how to read a trace, what token usage per node looks like

---

### Phase 3 — AWS Deployment + CI/CD (Week 3)
**Goal:** Production-grade deployment. PR on `main` triggers full pipeline.

#### Tasks

**Dockerize**
- [ ] `backend/Dockerfile` — multi-stage build, Python 3.11-slim
- [ ] `frontend/Dockerfile` — Node build stage → nginx serve
- [ ] `docker-compose.yml` — local stack: FastAPI + React + local Chroma + Redis

**Terraform Infra**
- [ ] `ecs.tf` — ECS Fargate cluster, task definition, service, ALB
- [ ] `opensearch.tf` — OpenSearch Serverless collection (replace local Chroma)
- [ ] `sqs.tf` — audit job queue + dead letter queue
- [ ] `secrets.tf` — Secrets Manager entries for all API keys
- [ ] `iam.tf` — least-privilege roles: ECS task role, Lambda role, GitHub Actions OIDC role
- [ ] `cloudwatch.tf` — log groups, X-Ray tracing, dashboard

**CI/CD**
- [ ] `.github/workflows/ci.yml` — on PR: ruff lint + mypy + pytest
- [ ] `.github/workflows/deploy.yml` — on main merge: Docker build → ECR push → ECS rolling deploy → CloudFront invalidation
- [ ] GitHub Actions uses OIDC → AWS IAM role (no static AWS keys in secrets)

**Frontend**
- [ ] `RepoInput.tsx` — URL input, submit triggers POST /audit
- [ ] `AgentStatusPanel.tsx` — WebSocket connection, live node status feed
- [ ] `GraphVisualization.tsx` — renders LangGraph node diagram (use LangGraph's Mermaid export)
- [ ] `ReportViewer.tsx` — renders final markdown report

#### Checkpoint
```bash
git tag v0.3-production-deployed
```
> Production checklist: HTTPS on ALB, no secrets in code or env vars, CloudWatch alarm on ECS task failures, LangSmith traces visible in production, GitHub Actions green on a test PR.

#### Learning Targets This Phase
- Terraform: state management, workspaces (dev/prod), why IaC matters
- GitHub Actions OIDC: why this is more secure than static AWS keys
- ECS Fargate: task definitions, service auto-scaling, rolling deploys

---

## 5. Claude Code Session Protocol

Follow this at the start of every session without exception:

```
1. Open VS Code, start Claude Code
2. Run: /memory load devaudit_context
3. Read CLAUDE.md (Claude Code does this automatically)
4. Update CLAUDE.md "Current Phase" field
5. State your session goal explicitly before coding starts:
   "Today I am implementing X. Success = Y."
6. Before any big structural change: git commit current state as checkpoint
7. End of session: update CLAUDE.md "Completed Checkpoints" + "Known Issues"
```

---

## 6. Checkpoints Reference

| Tag | Meaning | Gate |
|---|---|---|
| `v0.1-rag-and-graph` | RAG pipeline + LangGraph skeleton | pytest green, explain each node |
| `v0.2-mcp-and-full-agent` | MCP tools + full agent loop | runs on real repo, LangSmith traces |
| `v0.3-production-deployed` | AWS + CI/CD live | HTTPS, no hardcoded secrets, GH Actions green |

Before every phase transition:
```bash
git add . && git commit -m "checkpoint: <description>" && git tag <tag>
```

---

## 7. Plugins to Install

| Plugin | Purpose | When Needed |
|---|---|---|
| **Context7** | Live LangChain + LangGraph + AWS docs inline | Phase 1 start |
| **LangSmith VS Code** | View agent traces without leaving VS Code | Phase 2 start |

```bash
claude plugin install context7
```

---

## 8. Constraints (Non-Negotiable)

- **Never hardcode secrets.** All keys via `boto3` + Secrets Manager or local `.env` (gitignored).
- **Every PR must pass CI** (lint + types + tests) before merge.
- **Every phase must have a git tag** before moving on.
- **If you don't understand what Claude Code just wrote — stop and understand it before continuing.** Understanding > speed.
- **IAM roles follow least-privilege.** ECS task role gets only the permissions it needs, nothing else.
