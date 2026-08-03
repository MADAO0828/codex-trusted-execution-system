"""Project validation orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .adapters import all_adapters
from .constants import EXIT_DRIFT, EXIT_PASS, EXIT_UNTRUSTED
from .errors import Issue
from .manifest import CandidateManifest, stale_impact
from .models import CheckResult, ValidationReport


def _exit_for_statuses(statuses: list[str]) -> int:
    if any(status in {"untrusted", "malformed", "unreadable"} for status in statuses):
        return EXIT_UNTRUSTED
    if any(status in {"drift", "missing", "unknown"} for status in statuses):
        return EXIT_DRIFT
    return EXIT_PASS


def validate_project(
    root: str | Path,
    *,
    runtime_evidence: dict[str, Any] | None = None,
    expected_manifest: CandidateManifest | None = None,
    static_only: bool = False,
) -> ValidationReport:
    root_path = Path(root).resolve()
    if not root_path.exists() or not root_path.is_dir():
        issue = Issue("root-unreadable", "project root does not exist or is not a directory")
        return ValidationReport("untrusted", EXIT_UNTRUSTED, issues=[issue.as_dict()], root=str(root_path))
    checks: list[CheckResult] = []
    issues: list[dict[str, Any]] = []
    for adapter in all_adapters(root_path, runtime_evidence=runtime_evidence):
        try:
            result = adapter.inspect()
        except Exception as exc:  # adapters are a trust boundary; do not leak details
            result = CheckResult(adapter.category, "malformed", issues=[Issue("adapter-failure", exc.__class__.__name__).as_dict()])
        if static_only and result.category == "runtime-evidence" and result.status == "unknown":
            result.facts["static_only"] = True
        checks.append(result)
        issues.extend(result.issues)
    if expected_manifest is not None:
        impact = stale_impact(expected_manifest, root_path)
        if impact["stale"]:
            issues.append(Issue("candidate-stale", "candidate manifest no longer matches project files", details={"paths": impact["paths"]}).as_dict())
            checks.append(CheckResult("candidate", "drift", issues=[issues[-1]], facts=impact))
        else:
            checks.append(CheckResult("candidate", "pass", facts=impact))
    statuses = [item.status for item in checks if not (static_only and item.category == "runtime-evidence" and item.status == "unknown")]
    exit_code = _exit_for_statuses(statuses)
    status = "pass" if exit_code == EXIT_PASS else "drift" if exit_code == EXIT_DRIFT else "untrusted"
    return ValidationReport(status, exit_code, checks=checks, issues=issues, root=str(root_path), static_only=static_only)
