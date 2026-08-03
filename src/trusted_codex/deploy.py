"""Dry-run-first deployment with `.local` target confinement and rollback."""

from __future__ import annotations

import os
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .errors import Issue, UntrustedError
from .manifest import CandidateManifest, stale_impact
from .models import DeploymentAction, DeploymentResult
from .safeio import is_within, sha256_bytes


@dataclass(slots=True)
class DeployProfile:
    name: str
    root: Path
    targets: dict[str, bytes]


def _target_path(
    root: Path,
    target: str | Path,
    *,
    apply: bool = False,
    allow_authorized_absolute_targets: bool = False,
    authorized_absolute_targets: set[Path] | None = None,
) -> Path:
    path = Path(target)
    resolved = path.resolve() if path.is_absolute() else (root / path).resolve()
    local = (root / ".local").resolve()
    if is_within(resolved, local):
        return resolved
    authorized = authorized_absolute_targets or set()
    if path.is_absolute() and allow_authorized_absolute_targets and resolved in authorized:
        return resolved
    if path.is_absolute() and not allow_authorized_absolute_targets:
        raise UntrustedError("absolute deploy targets require explicit profile authorization")
    if path.is_absolute() and resolved not in authorized:
        raise UntrustedError("absolute deploy target is not authorized by the profile")
    if not path.is_absolute():
        raise UntrustedError("deploy target must remain under the project .local profile")
    if not is_within(resolved, local):
        raise UntrustedError("deploy target must remain under the project .local profile")
    return resolved


def plan_deploy(
    root: str | Path,
    artifacts: Mapping[str | Path, bytes | str],
    *,
    apply: bool = False,
    allow_authorized_absolute_targets: bool = False,
    authorized_absolute_targets: set[Path] | None = None,
    source_paths: Mapping[str | Path, Path] | None = None,
    candidate_manifest: CandidateManifest | None = None,
) -> list[DeploymentAction]:
    root_path = Path(root).resolve()
    actions: list[DeploymentAction] = []
    for target, content in sorted(artifacts.items(), key=lambda item: str(item[0])):
        data = content.encode("utf-8") if isinstance(content, str) else bytes(content)
        if source_paths and target in source_paths:
            try:
                Path(source_paths[target]).resolve().relative_to(root_path)
            except ValueError as exc:
                raise UntrustedError("candidate source must remain inside the project root") from exc
        resolved = _target_path(
            root_path,
            target,
            apply=apply,
            allow_authorized_absolute_targets=allow_authorized_absolute_targets,
            authorized_absolute_targets=authorized_absolute_targets,
        )
        try:
            target_label = resolved.relative_to(root_path).as_posix()
        except ValueError:
            target_label = str(resolved)
        actions.append(
            DeploymentAction(
                str(target),
                target_label,
                sha256_bytes(data),
                len(data),
                candidate_id=candidate_manifest.candidate_id if candidate_manifest else None,
                candidate_kind=candidate_manifest.candidate_kind if candidate_manifest else None,
                integration_package_id=candidate_manifest.integration_package_id if candidate_manifest else None,
                manifest_hash=candidate_manifest.digest() if candidate_manifest else None,
            )
        )
    return actions


def deploy(
    root: str | Path,
    artifacts: Mapping[str | Path, bytes | str],
    *,
    apply: bool = False,
    allow_authorized_absolute_targets: bool = False,
    authorized_absolute_targets: set[Path] | None = None,
    source_paths: Mapping[str | Path, Path] | None = None,
    candidate_manifest: CandidateManifest | None = None,
    validation_report: Mapping[str, Any] | Any | None = None,
) -> DeploymentResult:
    """Create a deployment plan and optionally atomically apply it.

    The default is a no-op dry run.  Applied writes are backed up under
    `.local/.trusted-codex-backup`; any failed write restores every prior file.
    """

    root_path = Path(root).resolve()
    candidate_binding = candidate_manifest.binding() if candidate_manifest else {}
    if apply:
        gate_issues: list[Issue] = []
        if validation_report is None:
            gate_issues.append(Issue("validation-gate-missing", "apply requires a current validation report with exit_code 0"))
        else:
            report_exit = getattr(validation_report, "exit_code", None)
            report_status = getattr(validation_report, "status", None)
            report_root = getattr(validation_report, "root", None)
            report_static_only = getattr(validation_report, "static_only", False)
            if isinstance(validation_report, Mapping):
                report_exit = validation_report.get("exit_code")
                report_status = validation_report.get("status")
                report_root = validation_report.get("root")
                report_static_only = bool(validation_report.get("static_only", False))
            if report_exit != 0 or report_status != "pass":
                gate_issues.append(Issue("validation-gate-failed", "apply requires validation report status=pass and exit_code=0"))
            elif not report_root or Path(str(report_root)).resolve() != root_path:
                gate_issues.append(Issue("validation-root-mismatch", "validation report must name the current project root"))
            if report_static_only:
                raw_checks = validation_report.get("checks", []) if isinstance(validation_report, Mapping) else getattr(validation_report, "checks", [])
                for check in raw_checks:
                    category = check.get("category") if isinstance(check, Mapping) else getattr(check, "category", None)
                    status = check.get("status") if isinstance(check, Mapping) else getattr(check, "status", None)
                    if category != "runtime-evidence" and status != "pass":
                        gate_issues.append(Issue("validation-static-failed", "static-only validation report contains a non-pass check"))
        if candidate_manifest is None:
            gate_issues.append(Issue("candidate-gate-missing", "apply requires a bound candidate manifest"))
        else:
            binding_errors = candidate_manifest.validate_binding()
            if binding_errors:
                gate_issues.append(Issue("candidate-binding-invalid", "candidate manifest binding is invalid", details={"errors": binding_errors}))
            impact = stale_impact(candidate_manifest, root_path)
            if impact["stale"]:
                gate_issues.append(Issue("candidate-stale", "candidate manifest is stale", details={"paths": impact["paths"]}))
            entry_map = {entry.path: entry for entry in candidate_manifest.entries}
            for target, content in artifacts.items():
                source_path = source_paths.get(target) if source_paths else None
                if source_path is not None:
                    try:
                        entry_key = source_path.resolve().relative_to(root_path).as_posix()
                    except ValueError:
                        gate_issues.append(Issue("candidate-source-outside", "artifact source is outside the project root"))
                        continue
                else:
                    target_path = Path(target)
                    try:
                        entry_key = (target_path.resolve() if target_path.is_absolute() else (root_path / target_path).resolve()).relative_to(root_path).as_posix()
                    except ValueError:
                        gate_issues.append(Issue("candidate-artifact-unbound", "external artifact requires an in-project source binding"))
                        continue
                entry = entry_map.get(entry_key)
                data = content.encode("utf-8") if isinstance(content, str) else bytes(content)
                if entry is None:
                    gate_issues.append(Issue("candidate-artifact-missing", "deploy artifact is absent from candidate manifest", details={"path": entry_key}))
                elif entry.sha256 != sha256_bytes(data) or entry.size != len(data):
                    gate_issues.append(Issue("candidate-artifact-drift", "deploy artifact bytes do not match candidate manifest", details={"path": entry_key}))
        if gate_issues:
            return DeploymentResult("untrusted", False, issues=[issue.as_dict() for issue in gate_issues], candidate_binding=candidate_binding)
    ordered_artifacts = sorted(artifacts.items(), key=lambda item: str(item[0]))
    try:
        actions = plan_deploy(
            root_path,
            artifacts,
            apply=apply,
            allow_authorized_absolute_targets=allow_authorized_absolute_targets,
            authorized_absolute_targets=authorized_absolute_targets,
            source_paths=source_paths,
            candidate_manifest=candidate_manifest,
        )
    except UntrustedError as exc:
        return DeploymentResult("untrusted", not apply, issues=[Issue("target-scope", str(exc)).as_dict()])
    if not apply:
        return DeploymentResult("dry-run", True, actions=actions, candidate_binding=candidate_binding)
    backup_dir = root_path / ".local" / ".trusted-codex-backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backups: dict[Path, bytes | None] = {}
    backup_records: list[dict[str, Any]] = []
    written: list[Path] = []
    try:
        for action, (_, content) in zip(actions, ordered_artifacts):
            target = Path(action.target) if Path(action.target).is_absolute() else root_path / action.target
            data = content.encode("utf-8") if isinstance(content, str) else bytes(content)
            previous = target.read_bytes() if target.exists() else None
            backups[target] = previous
            backup_key = sha256_bytes(str(target).encode("utf-8"))[:32]
            backup_path = backup_dir / f"{backup_key}.bak"
            if previous is not None:
                backup_path.write_bytes(previous)
            backup_records.append(
                {
                    "key": backup_key,
                    "exists": previous is not None,
                    "bytes": len(previous) if previous is not None else 0,
                    "sha256": sha256_bytes(previous) if previous is not None else None,
                }
            )
            (backup_dir / "manifest.json").write_text(
                json.dumps({"version": 1, "entries": backup_records}, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, temporary = tempfile.mkstemp(prefix=".trusted-codex-", dir=str(target.parent))
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, target)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
            written.append(target)
        # Keep only a compact state marker; backup bytes remain local and can be
        # inspected or removed by a later explicit cleanup operation.
        return DeploymentResult("applied", False, actions=actions, candidate_binding=candidate_binding)
    except Exception as exc:
        for target in reversed(written):
            previous = backups.get(target)
            try:
                if previous is None:
                    if target.exists():
                        target.unlink()
                else:
                    target.write_bytes(previous)
            except OSError:
                # Preserve the original failure while reporting rollback status.
                pass
        return DeploymentResult(
            "failed",
            False,
            actions=actions,
            rollback_performed=True,
            issues=[Issue("deploy-failed", f"deployment failed: {exc.__class__.__name__}").as_dict()],
            candidate_binding=candidate_binding,
        )


class DeploymentEngine:
    """Object wrapper useful for callers and tests."""

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

    def plan(self, artifacts: Mapping[str | Path, bytes | str], **kwargs: Any) -> list[DeploymentAction]:
        return plan_deploy(self.root, artifacts, **kwargs)

    def run(self, artifacts: Mapping[str | Path, bytes | str], *, apply: bool = False, **kwargs: Any) -> DeploymentResult:
        return deploy(self.root, artifacts, apply=apply, **kwargs)
