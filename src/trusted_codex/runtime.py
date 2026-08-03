"""Runtime evidence probing without creating agents or invoking external agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .constants import EXIT_DRIFT, EXIT_PASS, EXIT_UNTRUSTED
from .safeio import detect_secret, load_json


@dataclass(slots=True)
class RuntimeProbeResult:
    status: str
    supported: bool
    exit_code: int
    reason: str
    identity: dict[str, Any] = field(default_factory=dict)
    capabilities: dict[str, Any] = field(default_factory=dict)
    evidence_source: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "supported": self.supported,
            "exit_code": self.exit_code,
            "reason": self.reason,
            "identity": self.identity,
            "capabilities": self.capabilities,
            "evidence_source": self.evidence_source,
            "agent_creation_attempted": False,
        }


def probe_runtime(
    evidence: Mapping[str, Any] | str | Path | None = None,
) -> RuntimeProbeResult:
    """Validate formal runtime evidence.

    With no evidence, the result is explicitly ``unknown``.  This function has
    no agent-dispatch dependency by design and records that no agent creation
    was attempted in every result.
    """

    source: str | None = None
    value: Mapping[str, Any] | None
    if evidence is None:
        return RuntimeProbeResult("unknown", False, EXIT_DRIFT, "formal runtime evidence was not supplied")
    if isinstance(evidence, (str, Path)):
        path = Path(evidence)
        source = path.name
        try:
            loaded, _ = load_json(path)
        except Exception as exc:
            return RuntimeProbeResult("malformed", False, EXIT_UNTRUSTED, f"runtime evidence could not be read: {exc.__class__.__name__}", evidence_source=source)
        value = loaded if isinstance(loaded, Mapping) else None
    else:
        value = evidence
    if value is None:
        return RuntimeProbeResult("malformed", False, EXIT_UNTRUSTED, "runtime evidence must be an object", evidence_source=source)
    if detect_secret(str(value)):
        return RuntimeProbeResult("untrusted", False, EXIT_UNTRUSTED, "secret-like value detected in runtime evidence", evidence_source=source)
    required = ("runtime", "identity", "capabilities")
    missing = [name for name in required if name not in value]
    if missing:
        return RuntimeProbeResult("malformed", False, EXIT_UNTRUSTED, "required fields missing: " + ", ".join(missing), evidence_source=source)
    if value.get("formal") is not True:
        return RuntimeProbeResult("unsupported", False, EXIT_DRIFT, "evidence is not marked formal; runtime surface is unverified", identity=_safe_mapping(value.get("identity")), capabilities=_safe_mapping(value.get("capabilities")), evidence_source=source)
    if value.get("creates_agents") is True or value.get("agent_creation") is True:
        return RuntimeProbeResult("untrusted", False, EXIT_UNTRUSTED, "agent creation claims are forbidden for runtime-probe", identity=_safe_mapping(value.get("identity")), capabilities=_safe_mapping(value.get("capabilities")), evidence_source=source)
    return RuntimeProbeResult("pass", True, EXIT_PASS, "formal runtime evidence accepted", identity=_safe_mapping(value.get("identity")), capabilities=_safe_mapping(value.get("capabilities")), evidence_source=source)


def _safe_mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}
