"""Exceptions and issue values used internally.

No exception message should contain source file contents.  Callers can safely
serialize these errors for CI logs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Issue:
    code: str
    message: str
    path: str | None = None
    severity: str = "error"
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        value: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
        }
        if self.path:
            value["path"] = self.path
        if self.details:
            value["details"] = self.details
        return value


class TrustedCodexError(Exception):
    """Base class for expected, user-actionable failures."""


class UnreadableError(TrustedCodexError):
    """A path could not be read without exposing file contents."""


class MalformedError(TrustedCodexError):
    """A file or structured value failed parsing or schema validation."""


class UntrustedError(TrustedCodexError):
    """A file, path, or runtime claim failed a trust policy."""
