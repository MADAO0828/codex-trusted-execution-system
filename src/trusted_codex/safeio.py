"""Safe, secret-aware file and subprocess primitives."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Iterable

from .errors import Issue, MalformedError, UnreadableError

SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd)\s*[:=]\s*[^\s#]{8,}"),
    re.compile(r"\b(?:ghp|github_pat|sk|xox[baprs])-[-_A-Za-z0-9]{12,}\b"),
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    re.compile(r"(?i)\bauthorization\s*:\s*bearer\s+[^\s]+"),
)


def relative_path(root: Path, path: Path) -> str:
    """Return a stable POSIX relative path without leaking an absolute path."""

    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def is_within(path: Path, directory: Path) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
    except ValueError:
        return False
    return True


def detect_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def redact_text(text: str) -> str:
    """Redact probable secret values while preserving useful diagnostics."""

    redacted = text
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except (OSError, PermissionError) as exc:
        raise UnreadableError(f"cannot read {path.name}: {exc.__class__.__name__}") from exc
    return digest.hexdigest()


def read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except (OSError, PermissionError) as exc:
        raise UnreadableError(f"cannot read {path.name}: {exc.__class__.__name__}") from exc


def read_text_checked(path: Path, *, reject_secrets: bool = False) -> tuple[str, dict[str, Any]]:
    """Read UTF-8 text and report BOM/line-ending facts.

    UTF-8 BOM and CRLF are reported as findings instead of silently normalized;
    this lets validation distinguish drift from malformed input.
    """

    data = read_bytes(path)
    has_bom = data.startswith(b"\xef\xbb\xbf")
    try:
        text = data.decode("utf-8-sig" if has_bom else "utf-8")
    except UnicodeDecodeError as exc:
        raise UnreadableError(f"invalid UTF-8 in {path.name}") from exc
    facts = {
        "bom": has_bom,
        "crlf": b"\r\n" in data,
        "cr": b"\r" in data.replace(b"\r\n", b""),
        "bytes": len(data),
        "sha256": sha256_bytes(data),
    }
    facts["secret_detected"] = detect_secret(text)
    if reject_secrets and facts["secret_detected"]:
        raise MalformedError(f"secret-like value detected in {path.name}")
    return text, facts


def load_json(path: Path, *, reject_secrets: bool = True) -> tuple[Any, dict[str, Any]]:
    text, facts = read_text_checked(path, reject_secrets=reject_secrets)
    try:
        return json.loads(text), facts
    except json.JSONDecodeError as exc:
        raise MalformedError(f"malformed JSON in {path.name} at line {exc.lineno}") from exc


def load_toml(path: Path, *, reject_secrets: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    import tomllib

    text, facts = read_text_checked(path, reject_secrets=reject_secrets)
    try:
        return tomllib.loads(text), facts
    except tomllib.TOMLDecodeError as exc:
        raise MalformedError(f"malformed TOML in {path.name}") from exc


def run_safe(
    args: Iterable[str],
    *,
    cwd: Path | None = None,
    timeout: float = 10.0,
) -> tuple[int, str, str]:
    """Run a fixed argv command without a shell and redact output."""

    argv = [str(item) for item in args]
    try:
        completed = subprocess.run(
            argv,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, "", exc.__class__.__name__
    return completed.returncode, redact_text(completed.stdout), redact_text(completed.stderr)


def walk_files(root: Path, *, include_hidden: bool = True) -> list[Path]:
    """Return deterministic regular files, skipping common generated trees."""

    skip = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "node_modules"}
    found: list[Path] = []
    if not root.exists():
        return found
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(name for name in dirs if name not in skip)
        for filename in sorted(files):
            path = Path(directory) / filename
            if path.is_file():
                if include_hidden or not any(part.startswith(".") for part in path.relative_to(root).parts):
                    found.append(path)
    return sorted(found)


def issue_from_error(code: str, error: Exception, path: Path | None = None) -> Issue:
    return Issue(code=code, message=redact_text(str(error)), path=path.name if path else None)
