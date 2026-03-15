"""
CodeFixer node — STUB (Phase 1).

Phase 2 will implement:
- Claude Code SDK integration
- Patch generation for each Finding
- FileSystem MCP to write patched files
"""
from typing import Any

from app.agent.state import AuditState


def code_fixer_node(state: AuditState) -> dict[str, Any]:
    return {
        "patches": [],
        "current_node": "code_fixer",
    }
