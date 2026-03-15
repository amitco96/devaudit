"""
LangGraph StateGraph for DevAudit.

Flow:
  planner → security_auditor → architecture_analyst → code_fixer → report_writer → END

Conditional edge after planner:
  If errors list is non-empty → jump directly to report_writer (surface errors).
  Otherwise → proceed to security_auditor.
"""
from typing import Literal

from langgraph.graph import END, StateGraph

from app.agent.nodes.architecture_analyst import architecture_analyst_node
from app.agent.nodes.code_fixer import code_fixer_node
from app.agent.nodes.planner import planner_node
from app.agent.nodes.report_writer import report_writer_node
from app.agent.nodes.security_auditor import security_auditor_node
from app.agent.state import AuditState


def _route_after_planner(state: AuditState) -> Literal["security_auditor", "report_writer"]:
    """If the planner encountered errors, skip straight to the report."""
    if state.get("errors"):
        return "report_writer"
    return "security_auditor"


def build_graph() -> StateGraph:
    graph = StateGraph(AuditState)

    graph.add_node("planner", planner_node)
    graph.add_node("security_auditor", security_auditor_node)
    graph.add_node("architecture_analyst", architecture_analyst_node)
    graph.add_node("code_fixer", code_fixer_node)
    graph.add_node("report_writer", report_writer_node)

    graph.set_entry_point("planner")

    graph.add_conditional_edges(
        "planner",
        _route_after_planner,
        {
            "security_auditor": "security_auditor",
            "report_writer": "report_writer",
        },
    )

    graph.add_edge("security_auditor", "architecture_analyst")
    graph.add_edge("architecture_analyst", "code_fixer")
    graph.add_edge("code_fixer", "report_writer")
    graph.add_edge("report_writer", END)

    return graph


def compile_graph():
    """Return a compiled, runnable graph."""
    return build_graph().compile()
