"""Small serializable data models shared by package modules."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class CheckResult:
    category: str
    status: str
    issues: list[dict[str, Any]] = field(default_factory=list)
    paths: list[str] = field(default_factory=list)
    facts: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ValidationReport:
    status: str
    exit_code: int
    checks: list[CheckResult] = field(default_factory=list)
    issues: list[dict[str, Any]] = field(default_factory=list)
    root: str | None = None
    static_only: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "exit_code": self.exit_code,
            "root": self.root,
            "static_only": self.static_only,
            "checks": [item.as_dict() for item in self.checks],
            "issues": self.issues,
        }


@dataclass(slots=True)
class InventoryReport:
    root: str
    generated_at: str
    categories: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    candidate_manifest: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "generated_at": self.generated_at,
            "categories": self.categories,
            "candidate_manifest": self.candidate_manifest,
        }


@dataclass(slots=True)
class DeploymentAction:
    source: str
    target: str
    sha256: str
    bytes: int
    action: str = "write"
    candidate_id: str | None = None
    candidate_kind: str | None = None
    integration_package_id: str | None = None
    manifest_hash: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DeploymentResult:
    status: str
    dry_run: bool
    actions: list[DeploymentAction] = field(default_factory=list)
    rollback_performed: bool = False
    issues: list[dict[str, Any]] = field(default_factory=list)
    candidate_binding: dict[str, str] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "dry_run": self.dry_run,
            "actions": [item.as_dict() for item in self.actions],
            "rollback_performed": self.rollback_performed,
            "issues": self.issues,
            "candidate_binding": self.candidate_binding,
        }
