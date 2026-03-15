"""
SecurityAuditor node — full implementation.

Responsibilities:
1. Retrieve security-relevant code chunks via AuditRetriever.
2. Build a structured prompt with chunks as context.
3. Call LLM with temperature=0, requesting JSON output.
4. Parse JSON into List[Finding].
5. Update state with retrieved_chunks and security_findings.
"""
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.state import AuditState, Finding
from app.config import get_settings
from app.rag.embeddings import EmbeddingPipeline
from app.rag.retriever import AuditRetriever

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a senior application security engineer performing a code audit.
Analyze the provided code chunks and identify security vulnerabilities.

For each finding, output a JSON object with exactly these fields:
- severity: one of CRITICAL, HIGH, MEDIUM, LOW, INFO
- category: vulnerability class (e.g. injection, auth, crypto, dependency, exposure, xxe, ssrf, idor, rce, path-traversal)
- file_path: the source file where the issue appears (from metadata if available)
- line_hint: approximate location hint if visible, otherwise ""
- description: clear explanation of the vulnerability and why it is dangerous
- recommendation: specific, actionable remediation steps
- cwe_id: the most relevant CWE identifier (e.g. "CWE-89" for SQL injection)

Return ONLY a JSON array of finding objects. If no vulnerabilities are found, return [].
Do not include any explanation outside the JSON array.
"""


def _build_context(chunks: list) -> str:
    parts = []
    for i, doc in enumerate(chunks, 1):
        source = doc.metadata.get("source", "unknown")
        parts.append(f"--- Chunk {i} | {source} ---\n{doc.page_content}")
    return "\n\n".join(parts)


def _get_llm(settings):
    if settings.llm_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=settings.llm_model,
            api_key=settings.anthropic_api_key,
            temperature=0,
            max_tokens=4096,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=settings.llm_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )


def security_auditor_node(state: AuditState) -> dict[str, Any]:
    settings = get_settings()
    errors = list(state.get("errors", []))
    repo_id = state.get("repo_id", "")

    if not repo_id:
        errors.append("SecurityAuditor: repo_id is empty — planner node may have failed.")
        return {"errors": errors, "current_node": "security_auditor"}

    # Retrieve security-relevant chunks
    embedding_pipeline = EmbeddingPipeline(settings)
    retriever = AuditRetriever(settings, embedding_pipeline)
    chunks = retriever.retrieve_security_relevant(repo_id)

    if not chunks:
        logger.warning("SecurityAuditor: no chunks retrieved for repo_id=%s", repo_id)
        return {
            "retrieved_chunks": [],
            "security_findings": [],
            "current_node": "security_auditor",
            "errors": errors,
        }

    context = _build_context(chunks)
    llm = _get_llm(settings)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Audit the following code chunks:\n\n{context}"),
    ]

    findings: list[Finding] = []
    try:
        response = llm.invoke(messages)
        raw = response.content.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        parsed = json.loads(raw)
        if isinstance(parsed, list):
            for item in parsed:
                findings.append(
                    Finding(
                        severity=item.get("severity", "INFO"),
                        category=item.get("category", "unknown"),
                        file_path=item.get("file_path", ""),
                        line_hint=item.get("line_hint", ""),
                        description=item.get("description", ""),
                        recommendation=item.get("recommendation", ""),
                        cwe_id=item.get("cwe_id", ""),
                    )
                )
    except (json.JSONDecodeError, KeyError) as exc:
        logger.error("SecurityAuditor: failed to parse LLM response: %s", exc)
        errors.append(f"SecurityAuditor: JSON parse error — {exc}")

    return {
        "retrieved_chunks": chunks,
        "security_findings": findings,
        "current_node": "security_auditor",
        "errors": errors,
    }
