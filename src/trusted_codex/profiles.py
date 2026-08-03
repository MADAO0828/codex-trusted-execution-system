"""Read-only local deployment profile helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .safeio import load_toml, read_bytes


@dataclass(slots=True)
class LocalProfile:
    path: Path
    root: Path
    target_root: str = ".local"
    artifacts: dict[str, bytes | str] = field(default_factory=dict)
    runtime_evidence: Path | None = None
    allow_authorized_absolute_targets: bool = False
    authorized_absolute_targets: tuple[Path, ...] = ()
    source_paths: dict[str, Path] = field(default_factory=dict)
    manifest_path: Path | None = None
    validation_report_path: Path | None = None
    static_only: bool = False


def load_profile(path: str | Path, *, default_root: str | Path = ".") -> LocalProfile:
    profile_path = Path(path).resolve()
    if profile_path.parent.name != ".local":
        raise ValueError("profile must be located under the project .local directory")
    value, _ = load_toml(profile_path)
    root_value = value.get("root", value.get("project_root"))
    root = (profile_path.parent.parent if not root_value else (profile_path.parent / str(root_value)).resolve())
    target_root = str(value.get("target_root", value.get("deploy", {}).get("target_root", ".local")))
    if target_root != ".local" and not target_root.startswith(".local/"):
        raise ValueError("profiles may target only .local paths")
    artifacts: dict[str, str] = {}
    raw_artifacts = value.get("artifacts", value.get("targets", {}))
    if isinstance(raw_artifacts, dict):
        for target, source in raw_artifacts.items():
            if isinstance(source, str):
                possible_source = Path(source)
                if possible_source.is_absolute() and possible_source.exists():
                    try:
                        possible_source.resolve().relative_to(root.resolve())
                    except ValueError as exc:
                        raise ValueError("candidate source must remain inside the project root") from exc
            artifacts[str(target)] = str(source)
    deploy_value = value.get("deploy", {}) if isinstance(value.get("deploy", {}), dict) else {}
    allow_absolute = bool(value.get("allow_authorized_absolute_targets", deploy_value.get("allow_authorized_absolute_targets", False)))
    raw_authorized = value.get("authorized_absolute_targets", deploy_value.get("authorized_absolute_targets", []))
    if isinstance(raw_authorized, str):
        raw_authorized = [raw_authorized]
    if not isinstance(raw_authorized, list):
        raise ValueError("authorized_absolute_targets must be a list")
    authorized = tuple(Path(item).resolve() for item in raw_authorized if isinstance(item, str) and Path(item).is_absolute())
    raw_sources = value.get("sources", {})
    source_paths: dict[str, Path] = {}
    if isinstance(raw_sources, dict):
        for target, source in raw_sources.items():
            source_path = (root / str(source)).resolve() if not Path(str(source)).is_absolute() else Path(str(source)).resolve()
            try:
                source_path.relative_to(root.resolve())
            except ValueError as exc:
                raise ValueError("candidate source must remain inside the project root") from exc
            source_paths[str(target)] = source_path
            if source_path.is_file():
                artifacts[str(target)] = read_bytes(source_path)
            else:
                raise ValueError("source-backed target must name an existing project file")
    runtime = value.get("runtime_evidence", value.get("runtime_probe", {}).get("evidence"))
    evidence = (profile_path.parent / str(runtime)).resolve() if runtime else None
    manifest_value = value.get("manifest", value.get("candidate_manifest"))
    report_value = value.get("validation_report", value.get("validator_report"))
    manifest_path = (profile_path.parent / str(manifest_value)).resolve() if manifest_value else None
    report_path = (profile_path.parent / str(report_value)).resolve() if report_value else None
    return LocalProfile(profile_path, root, target_root, artifacts, evidence, allow_absolute, authorized, source_paths, manifest_path, report_path, bool(value.get("static_only", False)))


def profile_root(path: str | Path | None, *, default_root: str | Path = ".") -> tuple[Path, LocalProfile | None]:
    if not path:
        return Path(default_root).resolve(), None
    profile = load_profile(path, default_root=default_root)
    return profile.root, profile
