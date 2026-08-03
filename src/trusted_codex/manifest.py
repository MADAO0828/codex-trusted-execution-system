"""Deterministic candidate manifests and stale-impact calculations."""

from __future__ import annotations

import json
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .safeio import relative_path, sha256_file, walk_files

VALID_CANDIDATE_KINDS = ("simple", "complex", "build")


@dataclass(slots=True, frozen=True)
class ManifestEntry:
    path: str
    sha256: str
    size: int

    def as_dict(self) -> dict[str, Any]:
        return {"path": self.path, "sha256": self.sha256, "size": self.size}


@dataclass(slots=True)
class CandidateManifest:
    root: str
    profile: str = ".local"
    entries: list[ManifestEntry] = field(default_factory=list)
    algorithm: str = "sha256"
    version: int = 1
    candidate_id: str = ""
    candidate_kind: str = "simple"
    integration_package_id: str = ""
    declared_manifest_hash: str | None = field(default=None, repr=False, compare=False)
    legacy_identity: bool = field(default=False, repr=False, compare=False)

    def canonical_payload(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "algorithm": self.algorithm,
            "profile": self.profile,
            "candidate_id": self.candidate_id,
            "candidate_kind": self.candidate_kind,
            "integration_package_id": self.integration_package_id,
            "entries": [entry.as_dict() for entry in sorted(self.entries, key=lambda item: item.path)],
        }

    def digest(self) -> str:
        payload = json.dumps(self.canonical_payload(), ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    @property
    def manifest_hash(self) -> str:
        return self.digest()

    def as_dict(self) -> dict[str, Any]:
        value = self.canonical_payload()
        value["root"] = self.root
        value["manifest_hash"] = self.digest()
        return value

    def binding(self) -> dict[str, str]:
        """Return the identity tuple bound to this manifest hash."""

        return {
            "candidate_id": self.candidate_id,
            "candidate_kind": self.candidate_kind,
            "integration_package_id": self.integration_package_id,
            "manifest_hash": self.digest(),
        }

    def validate_binding(self, *, allow_legacy_hash: bool = True) -> list[str]:
        """Return schema/binding errors without exposing file contents."""

        errors: list[str] = []
        if self.candidate_kind not in VALID_CANDIDATE_KINDS:
            errors.append("candidate_kind must be simple, complex, or build")
        if not isinstance(self.candidate_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", self.candidate_id or ""):
            errors.append("candidate_id is malformed")
        if not isinstance(self.integration_package_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,255}", self.integration_package_id or ""):
            errors.append("integration_package_id is malformed")
        if self.algorithm != "sha256":
            errors.append("only sha256 manifests are supported")
        if self.declared_manifest_hash and self.declared_manifest_hash != self.digest():
            legacy_ok = allow_legacy_hash and self.legacy_identity and self.declared_manifest_hash == self._legacy_digest()
            if not legacy_ok:
                errors.append("manifest_hash does not bind to candidate identity and entries")
        return errors

    def _legacy_digest(self) -> str:
        payload = {
            "version": self.version,
            "algorithm": self.algorithm,
            "profile": self.profile,
            "entries": [entry.as_dict() for entry in sorted(self.entries, key=lambda item: item.path)],
        }
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "CandidateManifest":
        if not isinstance(value, dict):
            raise ValueError("manifest must be an object")
        entries = value.get("entries")
        if not isinstance(entries, list):
            raise ValueError("manifest entries must be a list")
        parsed: list[ManifestEntry] = []
        for item in entries:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not isinstance(item.get("sha256"), str):
                raise ValueError("manifest entry is malformed")
            size = item.get("size", 0)
            if not isinstance(size, int) or size < 0:
                raise ValueError("manifest entry size is malformed")
            parsed.append(ManifestEntry(item["path"], item["sha256"], size))
        identity_missing = any(field_name not in value for field_name in ("candidate_id", "candidate_kind", "integration_package_id"))
        if identity_missing:
            legacy_payload = {
                "version": int(value.get("version", 1)),
                "algorithm": str(value.get("algorithm", "sha256")),
                "profile": str(value.get("profile", ".local")),
                "entries": [entry.as_dict() for entry in parsed],
            }
            legacy_encoded = json.dumps(legacy_payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
            legacy_id = "legacy-" + hashlib.sha256(legacy_encoded).hexdigest()[:16]
            candidate_id = str(value.get("candidate_id") or legacy_id)
            candidate_kind = str(value.get("candidate_kind") or "simple")
            integration_id = str(value.get("integration_package_id") or ("legacy-" + hashlib.sha256(legacy_encoded).hexdigest()))
        else:
            candidate_id = str(value.get("candidate_id"))
            candidate_kind = str(value.get("candidate_kind"))
            integration_id = str(value.get("integration_package_id"))
        manifest = cls(
            root=str(value.get("root", "")),
            profile=str(value.get("profile", ".local")),
            entries=parsed,
            algorithm=str(value.get("algorithm", "sha256")),
            version=int(value.get("version", 1)),
            candidate_id=candidate_id,
            candidate_kind=candidate_kind,
            integration_package_id=integration_id,
            declared_manifest_hash=str(value.get("manifest_hash")) if value.get("manifest_hash") else None,
            legacy_identity=identity_missing,
        )
        if not identity_missing and not manifest.declared_manifest_hash:
            raise ValueError("manifest_hash is required")
        errors = manifest.validate_binding()
        if errors:
            raise ValueError("; ".join(errors))
        return manifest


def _candidate_paths(root: Path, profile: str = ".local") -> list[Path]:
    """Select canonical project sources, never arbitrary local outputs."""

    # Deployment profiles and generated reports are inputs to validation, not
    # candidate source material. Keep the default inventory stable and avoid
    # self-inclusion/TOCTOU when a manifest is written into `.local`.
    names = {"trusted-codex.toml", "pyproject.toml", "README.md"}
    selected = [path for path in walk_files(root) if path.name in names and ".local" not in path.relative_to(root).parts]
    canonical_rules = root / "AGENTS.md"
    if canonical_rules.is_file():
        selected.insert(0, canonical_rules)
    return sorted(set(selected))


def build_candidate_manifest(
    root: str | Path,
    paths: Iterable[str | Path] | None = None,
    *,
    profile: str = ".local",
    candidate_kind: str = "simple",
    candidate_id: str | None = None,
    integration_package_id: str | None = None,
) -> CandidateManifest:
    if candidate_kind not in VALID_CANDIDATE_KINDS:
        raise ValueError("candidate_kind must be simple, complex, or build")
    root_path = Path(root).resolve()
    selected = [Path(path) if Path(path).is_absolute() else root_path / Path(path) for path in paths] if paths is not None else _candidate_paths(root_path, profile)
    entries: list[ManifestEntry] = []
    for path in sorted({item.resolve() for item in selected}):
        if paths is not None:
            try:
                path.relative_to(root_path)
            except ValueError as exc:
                raise ValueError("candidate paths must remain inside the project root") from exc
            rel_parts = path.relative_to(root_path).parts
            lowered_name = path.name.lower()
            if ".trusted-codex-backup" in rel_parts or lowered_name in {"manifest.json", "validation-report.json"} or lowered_name.startswith("runtime-evidence") or (lowered_name.startswith("targets") and path.suffix.lower() == ".toml"):
                raise ValueError("candidate metadata and backup paths are not eligible")
        if not path.is_file():
            continue
        entries.append(ManifestEntry(relative_path(root_path, path), sha256_file(path), path.stat().st_size))
    # Identity is derived from the candidate shape and entries, not from an
    # absolute path, so manifests remain portable across checkouts.
    seed = {
        "profile": profile,
        "candidate_kind": candidate_kind,
        "entries": [entry.as_dict() for entry in sorted(entries, key=lambda item: item.path)],
    }
    seed_hash = hashlib.sha256(json.dumps(seed, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")).hexdigest()
    resolved_candidate_id = candidate_id or f"{candidate_kind}-{seed_hash[:16]}"
    resolved_integration_id = integration_package_id or f"{candidate_kind}-{seed_hash}"
    return CandidateManifest(str(root_path), profile, entries, candidate_id=resolved_candidate_id, candidate_kind=candidate_kind, integration_package_id=resolved_integration_id)


def stale_entries(manifest: CandidateManifest, root: str | Path) -> list[str]:
    """Return manifest paths that are missing or have changed bytes."""

    root_path = Path(root).resolve()
    stale: list[str] = []
    for entry in manifest.entries:
        path = root_path / Path(entry.path)
        if not path.is_file() or sha256_file(path) != entry.sha256 or path.stat().st_size != entry.size:
            stale.append(entry.path)
    return stale


def stale_impact(manifest: CandidateManifest, root: str | Path) -> dict[str, Any]:
    stale = stale_entries(manifest, root)
    return {
        "stale": bool(stale),
        "count": len(stale),
        "paths": stale,
        "manifest_hash": manifest.digest(),
    }
