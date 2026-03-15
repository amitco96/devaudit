"""
ArchitectureAnalyst node — STUB (Phase 1).

Phase 2 will implement:
- Dependency graph analysis
- Entry point detection
- Data flow mapping
"""
from typing import Any

from app.agent.state import AuditState


def architecture_analyst_node(state: AuditState) -> dict[str, Any]:
    return {
        "architecture_notes": "Stub: ArchitectureAnalyst not yet implemented (Phase 2).",
        "current_node": "architecture_analyst",
    }
