"""
Planner node — deterministic, no LLM calls.

Responsibilities:
1. Validate the repo_url is a GitHub URL.
2. Generate a stable repo_id from the URL.
3. Check if the repo is already ingested (Chroma collection exists).
4. If not ingested, run the RAG ingestion pipeline.
5. Set current_node = "planner".
"""
import re
from typing import Any

from app.agent.state import AuditState
from app.config import get_settings
from app.rag.embeddings import EmbeddingPipeline
from app.rag.ingestion import RepoIngester, _slugify_url

GITHUB_URL_PATTERN = re.compile(
    r"^https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
)


def planner_node(state: AuditState) -> dict[str, Any]:
    settings = get_settings()
    repo_url = state.get("repo_url", "").strip()

    errors = list(state.get("errors", []))

    # Validate URL
    if not GITHUB_URL_PATTERN.match(repo_url):
        errors.append(f"Invalid GitHub URL: {repo_url!r}")
        return {"errors": errors, "current_node": "planner"}

    repo_id = _slugify_url(repo_url)
    embedding_pipeline = EmbeddingPipeline(settings)

    # Only ingest if collection doesn't already exist
    if not embedding_pipeline.collection_exists(repo_id):
        ingester = RepoIngester(settings)
        chunks, _ = ingester.ingest(repo_url)
        embedding_pipeline.embed_and_store(chunks, repo_id)

    return {
        "repo_id": repo_id,
        "current_node": "planner",
        "errors": errors,
    }
