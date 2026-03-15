"""Tests for the LangGraph agent graph."""
from unittest.mock import MagicMock, patch

import pytest

from app.agent.graph import build_graph, compile_graph
from app.agent.nodes.architecture_analyst import architecture_analyst_node
from app.agent.nodes.code_fixer import code_fixer_node
from app.agent.nodes.planner import planner_node
from app.agent.nodes.report_writer import report_writer_node
from app.agent.state import AuditState


class TestGraphStructure:
    def test_graph_compiles(self):
        """Graph must compile without errors."""
        graph = compile_graph()
        assert graph is not None

    def test_graph_has_expected_nodes(self):
        graph = build_graph()
        node_names = set(graph.nodes.keys())
        expected = {"planner", "security_auditor", "architecture_analyst", "code_fixer", "report_writer"}
        assert expected.issubset(node_names)


class TestStubNodes:
    def test_architecture_analyst_returns_stub(self, base_audit_state):
        result = architecture_analyst_node(base_audit_state)
        assert "architecture_notes" in result
        assert result["current_node"] == "architecture_analyst"

    def test_code_fixer_returns_empty_patches(self, base_audit_state):
        result = code_fixer_node(base_audit_state)
        assert result["patches"] == []
        assert result["current_node"] == "code_fixer"

    def test_report_writer_no_findings(self, base_audit_state):
        result = report_writer_node(base_audit_state)
        assert "report_markdown" in result
        assert "DevAudit" in result["report_markdown"]
        assert result["current_node"] == "report_writer"

    def test_report_writer_with_findings(self, base_audit_state, sample_findings):
        state = {**base_audit_state, "security_findings": sample_findings}
        result = report_writer_node(state)
        report = result["report_markdown"]
        assert "CRITICAL" in report
        assert "CWE-89" in report
        assert "SQL injection" in report

    def test_report_writer_severity_ordering(self, base_audit_state, sample_findings):
        state = {**base_audit_state, "security_findings": sample_findings}
        result = report_writer_node(state)
        report = result["report_markdown"]
        # CRITICAL should appear before HIGH
        assert report.index("CRITICAL") < report.index("HIGH")


class TestPlannerNode:
    def test_planner_rejects_invalid_url(self, base_audit_state):
        state = {**base_audit_state, "repo_url": "not-a-url"}
        result = planner_node(state)
        assert result["errors"]
        assert "Invalid GitHub URL" in result["errors"][0]

    def test_planner_rejects_non_github_url(self, base_audit_state):
        state = {**base_audit_state, "repo_url": "https://gitlab.com/user/repo"}
        result = planner_node(state)
        assert result["errors"]

    @patch("app.agent.nodes.planner.EmbeddingPipeline")
    @patch("app.agent.nodes.planner.RepoIngester")
    def test_planner_skips_ingestion_if_collection_exists(
        self, mock_ingester_cls, mock_pipeline_cls, base_audit_state
    ):
        mock_pipeline = MagicMock()
        mock_pipeline.collection_exists.return_value = True
        mock_pipeline_cls.return_value = mock_pipeline

        result = planner_node(base_audit_state)

        assert result["repo_id"] == "github_com_testuser_testrepo"
        mock_ingester_cls.return_value.ingest.assert_not_called()
        assert not result["errors"]

    @patch("app.agent.nodes.planner.EmbeddingPipeline")
    @patch("app.agent.nodes.planner.RepoIngester")
    def test_planner_runs_ingestion_if_collection_missing(
        self, mock_ingester_cls, mock_pipeline_cls, base_audit_state, sample_documents
    ):
        mock_pipeline = MagicMock()
        mock_pipeline.collection_exists.return_value = False
        mock_pipeline_cls.return_value = mock_pipeline

        mock_ingester = MagicMock()
        mock_ingester.ingest.return_value = (sample_documents, "github_com_testuser_testrepo")
        mock_ingester_cls.return_value = mock_ingester

        result = planner_node(base_audit_state)

        mock_ingester.ingest.assert_called_once()
        mock_pipeline.embed_and_store.assert_called_once()
        assert not result["errors"]


class TestFullGraphRun:
    @patch("app.agent.nodes.security_auditor.AuditRetriever")
    @patch("app.agent.nodes.security_auditor.EmbeddingPipeline")
    @patch("app.agent.nodes.planner.EmbeddingPipeline")
    @patch("app.agent.nodes.planner.RepoIngester")
    def test_full_graph_runs_all_nodes(
        self,
        mock_ingester_cls,
        mock_planner_pipeline_cls,
        mock_auditor_pipeline_cls,
        mock_retriever_cls,
        base_audit_state,
        sample_documents,
        sample_findings,
    ):
        # Mock planner dependencies
        mock_planner_pipeline = MagicMock()
        mock_planner_pipeline.collection_exists.return_value = True
        mock_planner_pipeline_cls.return_value = mock_planner_pipeline

        # Mock security auditor dependencies
        mock_auditor_pipeline = MagicMock()
        mock_auditor_pipeline_cls.return_value = mock_auditor_pipeline

        mock_retriever = MagicMock()
        mock_retriever.retrieve_security_relevant.return_value = sample_documents
        mock_retriever_cls.return_value = mock_retriever

        # Mock LLM call
        import json
        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps(
            [
                {
                    "severity": "HIGH",
                    "category": "auth",
                    "file_path": "config.py",
                    "line_hint": "1",
                    "description": "Hardcoded password.",
                    "recommendation": "Use secrets manager.",
                    "cwe_id": "CWE-259",
                }
            ]
        )

        with patch("app.agent.nodes.security_auditor.ChatOpenAI") as mock_llm_cls:
            mock_llm_cls.return_value.invoke.return_value = mock_llm_response

            graph = compile_graph()
            final_state = graph.invoke(base_audit_state)

        assert final_state["current_node"] == "report_writer"
        assert final_state["report_markdown"]
        assert len(final_state["security_findings"]) == 1
        assert final_state["security_findings"][0]["severity"] == "HIGH"

    def test_graph_routes_to_report_on_planner_error(self, base_audit_state):
        """If planner sets errors, graph skips to report_writer."""
        error_state = {**base_audit_state, "repo_url": "not-valid"}

        with patch("app.agent.nodes.security_auditor.AuditRetriever"), \
             patch("app.agent.nodes.security_auditor.EmbeddingPipeline"):
            graph = compile_graph()
            final_state = graph.invoke(error_state)

        assert final_state["current_node"] == "report_writer"
        assert final_state["errors"]
