"""
ReportWriter node — minimal implementation (Phase 1).

Compiles security_findings into a structured Markdown report.
Phase 2 will add architecture notes + patch diffs.
"""
from typing import Any

from app.agent.state import AuditState

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}


def report_writer_node(state: AuditState) -> dict[str, Any]:
    findings = state.get("security_findings", [])
    repo_url = state.get("repo_url", "unknown")
    errors = state.get("errors", [])

    # Sort findings by severity
    sorted_findings = sorted(
        findings,
        key=lambda f: SEVERITY_ORDER.get(f.get("severity", "INFO"), 99),
    )

    lines = [
        f"# DevAudit Security Report",
        f"",
        f"**Repository:** {repo_url}",
        f"**Findings:** {len(findings)}",
        f"",
        "## Summary",
        "",
    ]

    # Severity breakdown
    for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
        count = sum(1 for f in findings if f.get("severity") == sev)
        if count:
            lines.append(f"- {sev}: {count}")

    lines += ["", "## Findings", ""]

    if not sorted_findings:
        lines.append("No security findings detected.")
    else:
        for i, finding in enumerate(sorted_findings, 1):
            lines += [
                f"### {i}. [{finding.get('severity', 'INFO')}] {finding.get('category', 'unknown').upper()} — {finding.get('cwe_id', '')}",
                f"",
                f"**File:** `{finding.get('file_path', 'unknown')}`",
                f"**Location:** {finding.get('line_hint', 'N/A')}",
                f"",
                f"**Description:**",
                f"{finding.get('description', '')}",
                f"",
                f"**Recommendation:**",
                f"{finding.get('recommendation', '')}",
                f"",
                "---",
                "",
            ]

    if errors:
        lines += ["## Errors During Audit", ""]
        for err in errors:
            lines.append(f"- {err}")

    report = "\n".join(lines)

    return {
        "report_markdown": report,
        "current_node": "report_writer",
    }
