import pytest
from langchain_core.documents import Document

from app.agent.state import AuditState, Finding
from app.config import Settings


@pytest.fixture
def mock_settings() -> Settings:
    """Settings with dummy keys — avoids real API calls in tests."""
    return Settings(
        openai_api_key="sk-test-fake",
        anthropic_api_key="sk-ant-test-fake",
        llm_provider="openai",
        llm_model="gpt-4o-mini",
        embedding_model="text-embedding-3-small",
        chroma_persist_dir="/tmp/chroma_test",
        langchain_tracing_v2=False,
    )


@pytest.fixture
def sample_documents() -> list[Document]:
    return [
        Document(
            page_content='password = "hardcoded_secret_123"',
            metadata={"source": "config.py", "repo_id": "test_repo"},
        ),
        Document(
            page_content='query = f"SELECT * FROM users WHERE id = {user_input}"',
            metadata={"source": "db.py", "repo_id": "test_repo"},
        ),
        Document(
            page_content="import os\nos.system(f'rm -rf {user_path}')",
            metadata={"source": "utils.py", "repo_id": "test_repo"},
        ),
    ]


@pytest.fixture
def sample_findings() -> list[Finding]:
    return [
        Finding(
            severity="HIGH",
            category="auth",
            file_path="config.py",
            line_hint="1",
            description="Hardcoded password detected.",
            recommendation="Use environment variables or a secrets manager.",
            cwe_id="CWE-259",
        ),
        Finding(
            severity="CRITICAL",
            category="injection",
            file_path="db.py",
            line_hint="1",
            description="SQL injection via f-string interpolation.",
            recommendation="Use parameterized queries.",
            cwe_id="CWE-89",
        ),
    ]


@pytest.fixture
def base_audit_state() -> AuditState:
    return AuditState(
        repo_url="https://github.com/testuser/testrepo",
        repo_id="github_com_testuser_testrepo",
        retrieved_chunks=[],
        security_findings=[],
        architecture_notes="",
        patches=[],
        report_markdown="",
        current_node="",
        errors=[],
    )
