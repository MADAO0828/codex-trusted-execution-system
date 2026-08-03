"""Correction packet schema and five trust failure classes."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from .safeio import detect_secret


class FailureClass(str, Enum):
    """The canonical five failure classes accepted in a correction packet."""

    IMPLEMENTATION_DEFECT = "implementation_defect"
    VERIFICATION_DEFECT = "verification_defect"
    SCOPE_GAP = "scope_gap"
    ENVIRONMENT_BLOCKER = "environment_blocker"
    TRANSPORT_UNKNOWN = "transport_unknown"

    # Compatibility aliases used by earlier drafts of this package.  Their
    # values remain canonical so packets never emit a sixth class.
    MALFORMED = IMPLEMENTATION_DEFECT
    UNTRUSTED = IMPLEMENTATION_DEFECT
    DRIFT = VERIFICATION_DEFECT
    MISSING = SCOPE_GAP
    UNREADABLE = ENVIRONMENT_BLOCKER


FIVE_FAILURE_CLASSES = tuple(item.value for item in FailureClass)


@dataclass(slots=True)
class CorrectionValidation:
    ok: bool
    errors: list[str] = field(default_factory=list)
    failure_class: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "errors": list(self.errors), "failure_class": self.failure_class}


@dataclass(slots=True)
class CorrectionPacket:
    packet_version: int
    packet_id: str
    goal: str
    failure_class: str
    observed: str
    expected: str
    evidence: list[dict[str, Any]]
    correction: str
    authorization: str
    write_scope: list[str]
    forbidden: list[str]
    verification: list[str]
    rollback: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "packet_version": self.packet_version,
            "packet_id": self.packet_id,
            "goal": self.goal,
            "failure_class": self.failure_class,
            "observed": self.observed,
            "expected": self.expected,
            "evidence": self.evidence,
            "correction": self.correction,
            "authorization": self.authorization,
            "write_scope": self.write_scope,
            "forbidden": self.forbidden,
            "verification": self.verification,
            "rollback": self.rollback,
            "metadata": self.metadata,
        }


REQUIRED_FIELDS = {
    "packet_version",
    "packet_id",
    "goal",
    "failure_class",
    "observed",
    "expected",
    "evidence",
    "correction",
    "authorization",
    "write_scope",
    "forbidden",
    "verification",
    "rollback",
}


def _contains_secret(value: Any) -> bool:
    if isinstance(value, str):
        return detect_secret(value)
    if isinstance(value, Mapping):
        return any(_contains_secret(key) or _contains_secret(item) for key, item in value.items())
    if isinstance(value, (list, tuple, set)):
        return any(_contains_secret(item) for item in value)
    return False


def validate_correction_packet(packet: Mapping[str, Any] | CorrectionPacket) -> CorrectionValidation:
    value = packet.as_dict() if isinstance(packet, CorrectionPacket) else packet
    if not isinstance(value, Mapping):
        return CorrectionValidation(False, ["packet must be an object"], FailureClass.MALFORMED.value)
    errors: list[str] = []
    missing = sorted(REQUIRED_FIELDS - set(value))
    if missing:
        errors.append("missing fields: " + ", ".join(missing))
    version = value.get("packet_version")
    if version != 1:
        errors.append("packet_version must be 1")
    packet_id = value.get("packet_id")
    if not isinstance(packet_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,127}", packet_id or ""):
        errors.append("packet_id is malformed")
    failure = value.get("failure_class")
    if isinstance(failure, FailureClass):
        failure = failure.value
    if failure not in FIVE_FAILURE_CLASSES:
        errors.append("failure_class must be one of the five supported values")
    for field_name in ("goal", "observed", "expected", "correction", "authorization", "rollback"):
        if not isinstance(value.get(field_name), str) or not value.get(field_name).strip():
            errors.append(f"{field_name} must be a non-empty string")
    for field_name in ("write_scope", "forbidden", "verification", "evidence"):
        if not isinstance(value.get(field_name), list):
            errors.append(f"{field_name} must be a list")
    if _contains_secret(value):
        errors.append("secret-like value detected")
    if errors:
        classification = FailureClass.IMPLEMENTATION_DEFECT.value if "secret-like value detected" in errors else FailureClass.IMPLEMENTATION_DEFECT.value
        return CorrectionValidation(False, errors, classification)
    return CorrectionValidation(True, [], None)


def is_valid_correction_packet(packet: Mapping[str, Any] | CorrectionPacket) -> bool:
    return validate_correction_packet(packet).ok


def build_correction_packet(**kwargs: Any) -> dict[str, Any]:
    """Build and validate a packet, raising ``ValueError`` on schema errors."""

    packet = {"packet_version": 1, **kwargs}
    result = validate_correction_packet(packet)
    if not result.ok:
        raise ValueError("; ".join(result.errors))
    return packet
