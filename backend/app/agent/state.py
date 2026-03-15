from typing import List, TypedDict

from langchain_core.documents import Document


class Finding(TypedDict):
    severity: str        # CRITICAL | HIGH | MEDIUM | LOW | INFO
    category: str        # injection | auth | crypto | dependency | exposure | ...
    file_path: str
    line_hint: str       # best-effort; not always available from chunk metadata
    description: str
    recommendation: str
    cwe_id: str          # e.g. "CWE-89"


class Patch(TypedDict):
    file_path: str
    description: str
    diff: str            # unified diff format


class AuditState(TypedDict):
    repo_url: str
    repo_id: str                      # slug of URL, used as Chroma collection name
    retrieved_chunks: List[Document]
    security_findings: List[Finding]
    architecture_notes: str
    patches: List[Patch]
    report_markdown: str
    current_node: str
    errors: List[str]
