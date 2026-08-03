"""Deterministic capacity and readiness calculations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping


def calculate_dispatch(runtime_headroom: int | None, policy_ceiling: int | None, active: int | None, eligible_ready: int | None) -> int:
    """Calculate dynamic dispatch capacity.

    The formula is intentionally kept visible in the public API:
    ``min(runtime_headroom, policy_ceiling-active, eligible_ready)``.  Negative
    inputs are treated as exhausted capacity rather than errors.
    """

    if runtime_headroom is None or policy_ceiling is None or active is None or eligible_ready is None:
        return 0
    if isinstance(runtime_headroom, Mapping) and str(runtime_headroom.get("status", "")).lower() in {"unknown", "unverified", "unsupported"}:
        return 0
    try:
        values = (int(runtime_headroom), int(policy_ceiling) - int(active), int(eligible_ready))
    except (TypeError, ValueError):
        return 0
    return max(0, min(values))


dynamic_dispatch_capacity = calculate_dispatch


@dataclass(slots=True)
class DispatchTask:
    id: str
    status: str = "pending"
    dependencies: list[str] = field(default_factory=list)
    locks: list[str] = field(default_factory=list)
    eligible: bool = True

    @classmethod
    def from_value(cls, value: Mapping[str, Any] | "DispatchTask") -> "DispatchTask":
        if isinstance(value, DispatchTask):
            return value
        task_id = value.get("id") or value.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            raise ValueError("task id is required")
        deps = value.get("dependencies", value.get("depends_on", []))
        locks = value.get("locks", value.get("runtime_lock", []))
        if isinstance(deps, str):
            deps = [deps]
        if isinstance(locks, str):
            locks = [locks]
        if not isinstance(deps, list) or not isinstance(locks, list):
            raise ValueError("dependencies and locks must be lists")
        return cls(task_id, str(value.get("status", "pending")), [str(item) for item in deps], [str(item) for item in locks], bool(value.get("eligible", True)))


def locks_conflict(required: Iterable[str], active: Iterable[str]) -> bool:
    active_set = {str(item) for item in active}
    return any(str(lock) in active_set for lock in required)


def filter_ready_tasks(
    tasks: Iterable[Mapping[str, Any] | DispatchTask],
    *,
    active_locks: Iterable[str] = (),
    completed_ids: Iterable[str] = (),
) -> list[DispatchTask]:
    """Filter tasks whose state, dependencies and locks permit dispatch."""

    complete = {str(item) for item in completed_ids}
    active = {str(item) for item in active_locks}
    parsed = [DispatchTask.from_value(task) for task in tasks]
    ready: list[DispatchTask] = []
    for task in parsed:
        if task.status not in {"pending", "ready", "queued"} or not task.eligible:
            continue
        if any(dep not in complete for dep in task.dependencies):
            continue
        if locks_conflict(task.locks, active):
            continue
        ready.append(task)
    return ready


def dispatch_summary(
    tasks: Iterable[Mapping[str, Any] | DispatchTask],
    *,
    runtime_headroom: int,
    policy_ceiling: int,
    active: int,
    active_locks: Iterable[str] = (),
    completed_ids: Iterable[str] = (),
) -> dict[str, Any]:
    ready = filter_ready_tasks(tasks, active_locks=active_locks, completed_ids=completed_ids)
    capacity = calculate_dispatch(runtime_headroom, policy_ceiling, active, len(ready))
    return {"capacity": capacity, "eligible_ready": len(ready), "ready_ids": [task.id for task in ready]}


PACKAGE_ENUMS = {
    "work_type": {"read", "write", "validate", "operate"},
    "risk_level": {"R0", "R1", "R2"},
    "state": {"PENDING", "RUNNING", "SUCCEEDED", "FAILED", "NOT_EXECUTED", "UNKNOWN"},
    "complexity": {"simple", "complex"},
    "requested_outcome": {"answer", "plan", "implementation"},
    "route": {"direct", "delegated", "sol_takeover"},
}


def validate_package_fields(package: Mapping[str, Any]) -> list[str]:
    """Validate orthogonal dispatch fields without making routing decisions."""

    errors: list[str] = []
    if not isinstance(package, Mapping):
        return ["package must be an object"]
    for field_name, allowed in PACKAGE_ENUMS.items():
        value = package.get(field_name)
        if value not in allowed:
            errors.append(f"{field_name} must be one of {sorted(allowed)}")
    integration_id = package.get("integration_package_id")
    if not isinstance(integration_id, str) or not integration_id.strip():
        errors.append("integration_package_id is required")
    return errors


validate_package_contract = validate_package_fields
