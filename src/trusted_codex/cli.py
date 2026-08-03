"""Command line entry points for ``trusted-codex``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .constants import EXIT_UNTRUSTED
from .correction import validate_correction_packet
from .deploy import deploy
from .inventory import build_inventory
from .manifest import CandidateManifest
from .profiles import profile_root
from .runtime import probe_runtime
from .safeio import load_json
from .validation import validate_project


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="trusted-codex", description="Static Codex trust validation and dry-run deployment")
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser("validate", help="validate rules, config, agents, skills, plugins, MCP, hooks, handoff, runtime evidence and Git security")
    validate.add_argument("--root", default=".", help="project root")
    validate.add_argument("--profile", help="read-only .local targets profile")
    validate.add_argument("--format", choices=("json",), default="json", help="output format (JSON is the stable machine-readable contract)")
    validate.add_argument("--static-only", action="store_true", help="allow a static pass without claiming runtime capability")
    validate.add_argument("--runtime-evidence", help="JSON evidence file (never creates agents)")
    validate.add_argument("--manifest", help="candidate manifest JSON")

    inventory = sub.add_parser("inventory", help="emit a secret-free static inventory")
    inventory.add_argument("--root", default=".", help="project root")
    inventory.add_argument("--profile", default=".local", help="candidate profile directory")
    inventory.add_argument("--output", help="write manifest JSON to this explicit path")
    inventory.add_argument("--runtime-evidence", help="JSON evidence file")

    deploy_parser = sub.add_parser("deploy", help="plan or apply a .local profile deployment")
    deploy_parser.add_argument("--root", default=".", help="project root")
    deploy_parser.add_argument("--profile", help=".local targets profile")
    deploy_parser.add_argument("--artifacts", help="JSON object mapping .local target paths to text values")
    deploy_parser.add_argument("--manifest", help="bound candidate manifest JSON required by --apply")
    deploy_parser.add_argument("--validation-report", help="current validator report JSON required by --apply")
    deploy_parser.add_argument("--apply", action="store_true", help="apply writes; omitted means dry-run")

    probe = sub.add_parser("runtime-probe", help="validate supplied formal runtime evidence without creating agents")
    probe.add_argument("--evidence", help="JSON evidence file")
    probe.add_argument("--profile", help="profile containing an evidence path")
    probe.add_argument("--ack-side-effects", action="store_true", help="explicitly acknowledge that this probe remains read-only")
    probe.add_argument("--root", default=".", help="unused compatibility option; no runtime is started")

    correction = sub.add_parser("validate-correction", help="validate a correction packet JSON")
    correction.add_argument("packet", help="packet JSON file")
    return parser


def _read_evidence(path: str | None) -> dict[str, Any] | None:
    if not path:
        return None
    value, _ = load_json(Path(path))
    return value if isinstance(value, dict) else None


def _read_manifest(path: str | None) -> CandidateManifest | None:
    if not path:
        return None
    value, _ = load_json(Path(path))
    return CandidateManifest.from_dict(value)


def _read_json_object(path: str | None) -> dict[str, Any] | None:
    if not path:
        return None
    value, _ = load_json(Path(path))
    if not isinstance(value, dict):
        raise ValueError("JSON report must be an object")
    return value


def _print(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            root, profile = profile_root(args.profile, default_root=args.root)
            evidence_path = args.runtime_evidence or (str(profile.runtime_evidence) if profile and profile.runtime_evidence else None)
            report = validate_project(root, runtime_evidence=_read_evidence(evidence_path), expected_manifest=_read_manifest(args.manifest), static_only=bool(args.static_only or (profile and profile.static_only)))
            _print(report.as_dict())
            return report.exit_code
        if args.command == "inventory":
            root, profile = profile_root(args.profile if args.profile and Path(args.profile).is_file() else None, default_root=args.root)
            candidate_profile = profile.target_root if profile else args.profile
            evidence_path = args.runtime_evidence or (str(profile.runtime_evidence) if profile and profile.runtime_evidence else None)
            report = build_inventory(root, runtime_evidence=_read_evidence(evidence_path), profile=candidate_profile)
            payload = report.as_dict()
            if args.output:
                output_path = Path(args.output).resolve()
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
            _print(payload)
            return 0
        if args.command == "deploy":
            artifacts: dict[str, str] = {}
            root, profile = profile_root(args.profile, default_root=args.root) if args.profile else (Path(args.root).resolve(), None)
            if profile:
                artifacts.update(profile.artifacts)
            if args.artifacts:
                value, _ = load_json(Path(args.artifacts))
                if isinstance(value, dict) and isinstance(value.get("artifacts"), dict):
                    value = value["artifacts"]
                if not isinstance(value, dict) or not all(isinstance(key, str) and isinstance(item, (str, list, int, float, bool, type(None))) for key, item in value.items()):
                    _print({"status": "malformed", "error": "artifacts must be a JSON object with scalar values"})
                    return EXIT_UNTRUSTED
                artifacts = {key: str(item) if not isinstance(item, str) else item for key, item in value.items()}
            manifest_path = args.manifest or (str(profile.manifest_path) if profile and profile.manifest_path else None)
            report_path = args.validation_report or (str(profile.validation_report_path) if profile and profile.validation_report_path else None)
            result = deploy(
                root,
                artifacts,
                apply=args.apply,
                allow_authorized_absolute_targets=bool(profile and profile.allow_authorized_absolute_targets),
                authorized_absolute_targets=set(profile.authorized_absolute_targets) if profile else None,
                source_paths=profile.source_paths if profile else None,
                candidate_manifest=_read_manifest(manifest_path),
                validation_report=_read_json_object(report_path),
            )
            _print(result.as_dict())
            return 0 if result.status in {"dry-run", "applied"} else EXIT_UNTRUSTED
        if args.command == "runtime-probe":
            if not args.ack_side_effects:
                _print({
                    "status": "unsupported",
                    "supported": False,
                    "exit_code": 1,
                    "reason": "--ack-side-effects is required; runtime-probe remains read-only and creates no agents",
                    "agent_creation_attempted": False,
                })
                return 1
            evidence = args.evidence
            if not evidence and args.profile:
                _, profile = profile_root(args.profile)
                evidence = str(profile.runtime_evidence) if profile and profile.runtime_evidence else None
            result = probe_runtime(evidence)
            _print(result.as_dict())
            return result.exit_code
        if args.command == "validate-correction":
            value, _ = load_json(Path(args.packet))
            result = validate_correction_packet(value)
            _print(result.as_dict())
            return 0 if result.ok else EXIT_UNTRUSTED
    except Exception as exc:
        _print({"status": "untrusted", "error": f"{exc.__class__.__name__}"})
        return EXIT_UNTRUSTED
    return EXIT_UNTRUSTED


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
